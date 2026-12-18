"""Synthetic fixtures and API timings. Dedicated, isolated trial containers only."""
import sys,time,math,statistics
from tests.integration import verify
from backend.storage import *
from backend.intake import assessment
from base64 import b64encode
def summarize(samples):
    if not samples:
        raise ValueError("samples must be non-empty")
    if any(not math.isfinite(x) or x <= 0 for x in samples):
        raise ValueError("samples must be finite positive numbers")
    s=sorted(samples)
    n=len(s)
    mid=n//2
    median=s[mid] if n%2 else (s[mid-1]+s[mid])/2
    p95=s[(95*n+99)//100-1]
    return {"n":n,"median_ms":median,"p95_ms":p95}

def require_trial():
    if env('DB_PORT')!='23965' or any(env(key) for key in ['MODELS','ASR','TTS','OCR','NOTIFY','SIS','CRM','ERP','EMBED','OA','POLICY']):
        raise SystemExit('仅限未配置外部服务的独立试用库')
def fakeid(t,i):return f'{t:04x}{i:020x}'
def seed_fixture():
    require_trial()
    with transaction() as c:
        for t in (7,8,74,19,21,23):
            if rows(c,t,limit=1):raise SystemExit('请使用空的专项测试库，禁止覆盖原记录')
        anchor=now().replace(hour=0,minute=0,second=0,microsecond=0)
        def write(t,n,fn):
            sql=f'INSERT INTO {tbl(t)} (rid,owner,state,data,created,updated) VALUES (%s,%s,%s,%s,%s,%s)'
            for offset in range(0,n,250):
                batch=[]
                for i in range(offset,offset+250):
                    date=anchor-dt.timedelta(days=(i%14 if i<90 else i%950+14))+dt.timedelta(seconds=i)
                    owner,state,payload=fn(i,date)
                    batch.append((fakeid(t,i),owner,state,js(payload),date,date))
                c.executemany(sql,batch)
            print(t,n,flush=True)
        plans=[assessment(s) for s in ['19岁 高中毕业 德语A2 机械装配 德国','17岁 中职在读 酒店 新加坡','初中毕业','36岁 本科毕业 机械装配 德国']]
        write(74,4000,lambda i,d:('staff','已确认',dict(plans=plans[i%4],number=i+1,source='合成表格',batch='synthetic')))
        write(7,4000,lambda i,d:('staff','签约' if i%5<2 else '流失',dict(title='德国双元制' if i%2 else '新加坡升学',reason='预算',channel=['展会','网站','校区'][i%3],closed=d.date().isoformat(),item=fakeid(74,i))))
        write(8,24000,lambda i,d:('staff','已记录',dict(lead=fakeid(7,i%4000),detail='合成跟进')))
        write(23,12000,lambda i,d:('staff','已提交',dict(detail='本日完成咨询，转入后续跟进。',team='咨询部')))
        write(19,4000,lambda i,d:('synthetic'+str(i%40),'已记录',dict(tag='希望倾诉')))
        write(21,4000,lambda i,d:('student','已结案',dict(first=2,star=5,category='教学服务')))
        put(c,35,'benchmark','虚构数据',{'target':day()},'bench-v1')

def bench(port,count,destination,only=None):
    require_trial()
    with transaction() as c:
        if not fetch(c,35,ref='bench-v1'):raise SystemExit('需先在同一专项测试栈生成测试记录')
    verify.url=f'http://127.0.0.1:{port}/api/'
    client=verify.client('manager')
    payload={'base64':b64encode(('年龄,学历,意向\n'+('19,高中毕业,德国\n'*500)).encode()).decode(),'name':'benchmark.csv','consent':True}
    def weight():
        client('weights',{})
        with transaction() as c:
            return rows(c,70,state='待审核',limit=1)[0]['weights']
    jobs={'base':lambda:client('base')['label'],
          'weekly':lambda:client('report',dict(start=day(-6),end=day(),kind='员工周报')),
          'full':lambda:client('report',dict(start=day(-6),end=day(),kind='综合报告')),
          'weights':weight,
          'upload500':lambda:[a['plans'] for a in client('intake',payload)['items']]}
    out={}
    for name,job in jobs.items():
        if only and name not in only:continue
        samples=[]
        for iteration in range(count+1):
            if name=='upload500' and iteration and iteration%10==0:
                client=verify.client('manager')
            t=time.perf_counter_ns()
            value=job()
            ms=(time.perf_counter_ns()-t)/1e6
            signature=digest(js(value))
            if not iteration:expected=signature
            elif signature!=expected:raise ValueError('结果不稳定 '+name)
            if iteration:samples.append(ms)
        out[name]=dict(**summarize(samples),samples=samples,signature=expected)
        print(name,'median',round(out[name]['median_ms'],2),'p95',round(out[name]['p95_ms'],2),signature[:10],flush=True)
        destination.write_text(js(out),encoding='utf8')
if __name__=='__main__':
    if sys.argv[1:]==['seed']:seed_fixture()
    else:
        port,count,target,*names=sys.argv[1:]
        assert port in ('18778','18779') and 1<=int(count)<=50
        bench(int(port),int(count),Path(target),names)
