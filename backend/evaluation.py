from backend.dialogue import *
from backend.destinations import CORE
from decimal import Decimal,InvalidOperation

def meter(c,u,agent,name,reply):
    usage=reply.get('usage') or {}
    if not isinstance(usage,dict):usage={}
    incoming,outgoing=(usage.get(k) for k in ('prompt_tokens','completion_tokens'))
    known=all(type(x)==int and 0<=x<=10**9 for x in (incoming,outgoing))
    cost=None
    if known:
        try:
            rates=json.loads(env('TOKEN_RATES','{}'))[name]
            a,b=map(lambda x:Decimal(str(x)),rates)
            if 0<=a<=10**7 and 0<=b<=10**7:cost=float((a*incoming+b*outgoing)/1000000)
        except (InvalidOperation,ValueError,TypeError,KeyError):pass
    put(c,69,u,'计量',dict(agent=agent,generator=name,tokens=incoming+outgoing if known else None,cost=cost))

def score(c,x,u):
    q=x['question'];r=x['role'];flag=risk(q)
    refs=[] if flag else retrieve(c,q,r)
    agent='学员' if r=='student' else '员工' if r in EMP else '客服'
    source=[mask(a['detail'])[:650] for a in refs]
    reply=''
    if refs:
        direct=refs[0].get('faq') and grams(refs[0]['title'])<=grams(q)
        reply=(source[0] if direct else model(c,agent,u,q,{'知识':source,'身份':agent,'风险':'常规','流程':'仅咨询'})) or source[0][:600]
    supported=bool(reply) and any(reply in s for s in source)
    match=x['expected'] in reply if not flag else x['risk']==flag
    cited=any(x['expected'] in s for s in source) if not x['risk'] else None
    return dict(title=x['title'],role=r,country=x['country'],risk=x['risk'],detected=flag,handoff=bool(flag)==bool(x['risk']),
        passed=bool(match and flag==x['risk'] and (flag or cited)),cited=cited,unverified=bool(reply) and not supported,
        answer=mask(reply)[:400],sources=[a['title'] for a in refs])

def view(c,r):
    allowed(r,BOSS)
    usage=rows(c,69,state='计量',limit=500)
    history=rows(c,68,state='已测',limit=100)
    summary={}
    for field in ('passed','cited','unverified','handoff'):
        values=[x[field] for x in history if x[field]!=None]
        summary[field]=round(100*sum(values)/len(values),1) if values else None
    return dict(cases=rows(c,68,state='用例',limit=None),countries=list(CORE)+list(TRACKS),history=history,summary=summary,
        calls=len(usage),tokens=sum(x['tokens'] or 0 for x in usage),unknown=sum(x['tokens']==None for x in usage),
        cost=round(sum(x['cost'] for x in usage),8) if usage and all(x['cost']!=None for x in usage) else None)

def manage(c,u,r,op,d):
    allowed(r,BOSS)
    if op=='case_add':
        role=field(d,'role');country=field(d,'country');flag=field(d,'risk')
        require(role in ('guest','student','staff') and country in {*CORE,*TRACKS} and flag in ('常规','退费退单','家庭困难','紧急关怀'),'标签不正确')
        q=field(d,'question',200)
        expected=field(d,'expected',80) if flag=='常规' else flag
        require(mask(q)==q and not re.search(BLOCK,q,re.I) and mask(expected)==expected,'请使用脱敏用例')
        return dict(id=put(c,68,u,'用例',dict(title=country+' · '+flag,role=role,country=country,risk='' if flag=='常规' else flag,question=q,expected=expected)))
    x=must(c,68,d.get('id'),['用例'])
    result=score(c,x,u)
    put(c,68,u,'已测',dict(result,test=x['rid']))
    return result
