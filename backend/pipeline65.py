"""Paginated CRM views and cohort snapshots. Currency inputs in integer fen."""
from backend.business import *
from backend.destinations import CORE,TRACKS
from statistics import median
from decimal import Decimal
from collections import defaultdict

def metrics(total,won,lost,spent_cents,cycle_days):
    values=[total,won,lost]+([] if spent_cents is None else [spent_cents])
    if not isinstance(cycle_days,(tuple,list)) or any(type(x)!=int or x<0 for x in values+list(cycle_days)) or won+lost>total or len(cycle_days)>won:
        raise ValueError('invalid cohort')
    closed=won+lost
    remaining=total-closed
    cac=forecast=None
    if won and spent_cents is not None:
        q,r=divmod(spent_cents,won)
        cac=q+int(2*r>=won)
    if closed>=10:
        q,r=divmod(10*remaining*won,closed)
        forecast=(q+int(2*r>=closed))/10
    return dict(open=remaining,cac_cents=cac,median_days=median(cycle_days) if cycle_days else None,expected_wins=forecast)

PARTS={'leads':7,'pool':64,'follow':8,'customers':65}
def crm(c,u,r,page,batch,part,size=50):
    allowed(r,LEADS)
    require(not batch or batch in (*TRACKS,*CORE),'无效的国家')
    require(not part or part in PARTS,'未知列表')
    from backend.server import public
    result=dict(page=page,part=part,totals={})
    for name,i in PARTS.items():
        if part and part!=name:continue
        args=[];where=["a.state='可认领'" if i==64 else "a.state!='已归档'"]
        src=tbl(i)+' a'
        if r not in BOSS and i!=64:
            where.append('a.owner=%s');args.append(u)
        lead='a'
        if i in (8,65):
            src+=" JOIN "+tbl(7)+" b ON b.rid=CAST(JSON_UNQUOTE(JSON_EXTRACT(a.data,'$.lead')) AS CHAR CHARACTER SET ascii)"
            lead='b'
            if r not in BOSS:where.append('b.owner=%s');args.append(u)
        if batch:
            where.append(f"JSON_UNQUOTE(JSON_EXTRACT({lead}.data,'$.title')) LIKE %s")
            args.append(batch+'%')
        tail=' FROM '+src+' WHERE '+' AND '.join(where)
        c.execute('SELECT COUNT(*) n'+tail,args)
        result['totals'][name]=c.fetchone()['n']
        c.execute('SELECT a.*'+tail+' ORDER BY a.created DESC,a.rid DESC LIMIT %s OFFSET %s',args+[size,(page-1)*size])
        items=[record(x) for x in c.fetchall()]
        result[name]=[{k:x.get(k) for k in ('title','rid','state','suggest','created')} if i==64 else public(x) for x in items]
    return result

def refresh(c,u,sample=False):
    require(not sample or LOCAL_DEMO,'仅演示模式允许合成样本',403)
    groups=defaultdict(list)
    for x in rows(c,7,limit=None):
        if bool(x.get('synthetic'))==sample and x['state'] in ('跟进中','签约','流失'):
            groups[(x['created'].strftime('%Y-%m'),x.get('channel','未知'))].append(x)
    spend={(x['month'],x['channel']):x['cents'] for x in rows(c,5,state='已登记',limit=None) if x.get('sample')==sample}
    result=[]
    for month,channel in sorted(set(groups)|set(spend),reverse=True):
        cohort=groups[(month,channel)]
        wins=[x for x in cohort if x['state']=='签约']
        durations=[(dt.date.fromisoformat(x['closed'])-x['created'].date()).days for x in wins if x.get('closed')]
        won=len(wins);lost=sum(x['state']=='流失' for x in cohort);total=len(cohort)
        touched=sum(bool(x.get('last')) or x['state']=='签约' for x in cohort)
        amount=spend.get((month,channel))
        row=metrics(total,won,lost,amount,[d for d in durations if d>=0])
        result.append(dict(row,channel=channel,month=month,won=won,lost=lost,total=total,spent=amount,
                           conversion=round(100*won/total,2) if total else None,effective=round(100*touched/total,2) if total else None))
    ref='cohort65-'+str(sample)
    x=fetch(c,5,ref=ref,lock=True)
    data=dict(items=result,sample=sample,stamp=str(now())[:19])
    if x:change(c,5,x,d=data)
    else:put(c,5,u,'汇总',data,ref)
    return data

def snapshot(c,u,r,sample):
    allowed(r,BOSS)
    require(not sample or LOCAL_DEMO,'仅限演示环境',403)
    return fetch(c,5,ref='cohort65-'+str(sample)) or refresh(c,u,sample)

def manage(c,u,r,op,d):
    allowed(r,BOSS)
    sample=d.get('sample')=='1'
    require(not sample or LOCAL_DEMO,'仅限演示环境',403)
    if op=='channel_spend':
        value=field(d,'amount',12)
        require(re.fullmatch(r'[0-9]{1,8}(\.[0-9]{1,2})?',value),'请核对金额')
        channel=mask(field(d,'channel',50));month=field(d,'month',7)
        require(re.fullmatch(r'20[0-9]{2}-(0[1-9]|1[0-2])',month) and month<=day()[:7],'月份无效')
        ref=digest(js([sample,month,channel]))
        x=fetch(c,5,ref=ref,lock=True)
        data=dict(month=month,channel=channel,cents=int(Decimal(value)*100),sample=sample)
        if x:change(c,5,x,d=data)
        else:put(c,5,u,'已登记',data,ref)
        audit(c,u,'录入渠道月费',ref)
    refresh(c,u,sample)

def scheduled():
    with transaction() as c:refresh(c,'admin')
