"""Short claims, external delivery outside transactions, fenced acknowledgements."""
from backend.business import *
import asyncio,time
TARGETS=('CRM','ERP','OA','SIS','NOTIFY')
def claim(c,t):
    enabled=[k for k in TARGETS if env(k)]
    if not enabled:return
    sql=f"""SELECT * FROM {tbl(36)} WHERE owner IN ({','.join(['%s']*len(enabled))})
        AND state IN ('待投递','待重试','投递中')
        AND COALESCE(CAST(JSON_UNQUOTE(JSON_EXTRACT(data,'$.dueAt')) AS UNSIGNED),0)<=%s
        ORDER BY created,rid LIMIT 1 FOR UPDATE"""
    c.execute(sql,enabled+[t]);x=record(c.fetchone())
    if not x:return
    lease=uid()
    change(c,36,x,'投递中',dict(lease=lease,dueAt=t+60))
    return dict(event=x['rid'],target=x['target'],kind=x['kind']),x['owner'],lease

def confirm(c,event,lease,accepted,t):
    x=fetch(c,36,rid=event,lock=True)
    if not x or x['state']!='投递中' or x['lease']!=lease:return False
    n=x.get('attempts',0)+1
    state='已投递' if accepted else '待补偿' if n>=5 else '待重试'
    change(c,36,x,state,dict(attempts=n,lease='',dueAt=t+30*2**(n-1) if state=='待重试' else 0))
    if state=='待补偿':notify(c,'admin','投递失败，请检查服务后补偿',event)
    return True

def deliver():
    with transaction() as c:item=claim(c,int(time.time()))
    if not item:return False
    data,name,lease=item
    try:
        res=remote(name,data)
        ok=res.get('accepted') is True and res.get('event',data['event'])==data['event']
    except Exception:ok=False
    with transaction() as c:confirm(c,data['event'],lease,ok,int(time.time()))
    return True

def duty(c):
    x=fetch(c,4,ref='duty65')
    return x['name'] if x and fetch(c,2,ref=x['name'])['state']=='启用' else recipient(c,'manager')

def alarms(c):
    counts={}
    c.execute(f"SELECT state,COUNT(*) n FROM {tbl(36)} WHERE state!='已投递' GROUP BY state")
    for x in c.fetchall():counts[x['state']]=x['n']
    flags=[]
    if sum(counts.values())>=50:flags.append('待投递积压至少 50 条')
    if counts.get('待补偿'):flags.append('存在待人工补偿事件')
    if not cache.get('worker65'):flags.append('投递进程心跳超时')
    if cache.get('error65'):flags.append('近五分钟出现服务异常')
    if cache.get('slow65'):flags.append('近五分钟出现超过三秒的请求')
    return counts,flags

def tick(c):
    from backend.checkin import sweep
    sweep(c,now())
    to=duty(c)
    for row in rows(c,20,state='待介入',limit=None):
        if row.get('escalated') or (now()-row['created']).total_seconds()<(300 if row.get('level')=='紧急' else 900):continue
        x=fetch(c,20,rid=row['rid'],lock=True)
        if x.get('escalated') or x['state']!='待介入':continue
        change(c,20,x,d=dict(escalated=to,escalatedAt=now()))
        notify(c,to,'风险超时，请协调负责老师介入',x['case'])
        task(c,to,'风险超时督办',x['case'])
        outbox(c,'NOTIFY',x['case'],'值班升级')
    for flag in alarms(c)[1]:
        key='alert:'+flag
        if not cache.get(key):
            notify(c,to,flag,'ops')
            cache.setex(key,900,'1')

async def worker():
    last=0
    while True:
        try:
            await asyncio.to_thread(cache.setex,'worker65',90,str(now()))
            if time.time()-last>=30:
                def sweep():
                    with transaction() as c:tick(c)
                await asyncio.to_thread(sweep)
                last=time.time()
            for _ in range(5):
                if not await asyncio.to_thread(deliver):break
        except Exception as e:print('dispatch:',type(e).__name__)
        await asyncio.sleep(3)

def view(c,r):
    allowed(r,BOSS)
    counts,warnings=alarms(c)
    return dict(counts=counts,warnings=warnings,heartbeat=cache.get('worker65'),duty=duty(c),
        targets={k:bool(env(k)) for k in TARGETS},items=[{k:x.get(k) for k in ('owner','kind','state','rid','attempts','dueAt')} for s in ('待补偿','待重试','投递中','待投递') for x in rows(c,36,state=s,limit=50)])
def manage(c,u,r,op,d):
    allowed(r,BOSS)
    if op=='retry_event':
        x=must(c,36,d.get('id'),['待补偿','待重试'])
        require(x['owner'] in TARGETS and env(x['owner']),'请先配置接收服务',409)
        change(c,36,x,'待投递',dict(attempts=0,dueAt=0,manual=u))
        audit(c,u,'重新投递',x['rid'])
    else:
        name=field(d,'name',28)
        require(persona(c,name) in BOSS,'请选择在岗主管或管理员')
        x=fetch(c,4,ref='duty65',lock=True)
        if x:change(c,4,x,d=dict(name=name))
        else:put(c,4,u,'生效',dict(name=name),'duty65')
        audit(c,u,'变更值班人',name)
