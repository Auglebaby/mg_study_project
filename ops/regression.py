"""Evaluate the labelled set before approving a model or knowledge revision."""
from backend.evaluation import *

def fingerprint(c):
    cases=sorted((x['rid'],x['revision']) for x in rows(c,68,state='用例',limit=None))
    docs=sorted((x['rid'],x['revision']) for x in rows(c,9,state='已发布',limit=None) if not x.get('until') or x['until']>=day())
    return digest(js([cases,docs,env('MODELS'),env('EMBED_MODEL'),ROUTES,BOUND]))

def run():
    with transaction() as c:
        revision=fingerprint(c)
        cases=rows(c,68,state='用例',limit=None)
    if not cases:raise SystemExit('请先建立带标签的评测集')
    outcomes=[]
    for case in cases:
        with transaction() as c:
            result=manage(c,'admin','admin','case_run',dict(id=case['rid']))
            outcomes.append(result)
    scores={}
    for key in ('passed','handoff','cited','unverified'):
        values=[x[key] for x in outcomes if x[key]!=None]
        scores[key]=round(sum(values)*100/len(values),2) if values else None
    with transaction() as c:
        if revision!=fingerprint(c):raise SystemExit('评测过程中配置或资料已改变，请重新运行')
        put(c,68,'admin','回归',dict(release=revision,summary=scores,count=len(cases)))
    print('Regression',len(outcomes),scores,'revision',revision)
    return scores

def ready(c):
    last=rows(c,68,state='回归',limit=1)
    if not last or last[0]['release']!=fingerprint(c) or env('EVAL_APPROVED')!=last[0]['release']:return False
    try:
        thresholds=json.loads(env('EVAL_LIMITS'))
        for k in ('passed','handoff','cited','unverified'):
            limit=thresholds[k]
            if type(limit) not in (int,float) or not 0<=limit<=100:return False
            value=last[0]['summary'][k]
            if value is None or (value>limit if k=='unverified' else value<limit):return False
        return True
    except (ValueError,TypeError,KeyError):return False

if __name__=='__main__':run()
