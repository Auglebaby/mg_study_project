"""Synthetic fixture for offline demo and a dedicated throwaway QA stack only."""
from backend.business import *
from backend.destinations import TRACKS,programme,description,title
import csv
BATCH='world-v1'
def applicants(country,majors):
    if len(majors)!=3:raise ValueError('需要三个专业')
    channels=('开放日','官网','转介绍','合作机构')
    pattern=('跟进中',)*5+('签约','签约','流失','流失','签约')
    offset=list(TRACKS).index(country)
    for i in range(50):
        grad=(i//3+offset)%2
        yield dict(alias=f'{country}申请人{i+1:02d}',country=country,age=(22 if grad else 18)+(i*3+offset)%7,
            education=('高中毕业','本科毕业')[grad],major=majors[i%3],channel=channels[(i+offset)%4],state=pattern[(i+offset)%10])

def samples():
    for country,(_, *majors) in TRACKS.items():
        yield from applicants(country,majors)

def export_csv():
    with (ROOT/'docs'/'examples'/'八国申请人400名.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f)
        out.writerow(['虚构客户','意向国家','年龄','学历','方向','渠道','模拟状态'])
        for x in samples():out.writerow(list(x.values()))

def seed_world(c,qa=False):
    if not LOCAL_DEMO:
        if not qa or env('DB_PORT')!='23965' or env('WORLD_QA')!='1':raise RuntimeError('仅在独立试用库造数')
        c.execute('SELECT DATABASE() AS db')
        if c.fetchone()['db']!='mxedu':raise RuntimeError('错误环境')
    if fetch(c,35,ref=BATCH):return 0
    put(c,35,'system','完成',dict(action='八国虚拟咨询',target=BATCH),BATCH)
    for i,k in enumerate(TRACKS):
        put(c,12,'admin','上架',programme(k),'world:'+k)
        put(c,9,'admin','已发布',dict(title=title(k),detail=description(k),source='本地虚构项目',scope='公共',synthetic=True,until=''),'world:'+k)
        put(c,13,'staff','开放',dict(title=k+'留学规划分享会 · 模拟',time='14:00',due=day(8+i),detail=programme(k)['special'],location='线上体验室',cap=30,joined=0,mode='站内报名',synthetic=True,country=k),'world:'+k)
    batch=put(c,73,'staff','已复核',dict(count=400,format='csv',object='',synthetic=True),BATCH)
    pending={}
    def add(t,state,**fields):
        key=uid()
        pending.setdefault(t,[]).append((key,'staff',state,js(dict(fields,synthetic=True)),stamp,stamp))
        return key
    for i,x in enumerate(samples(),1):
        k=x['country']
        stamp=now()-dt.timedelta(days=(i-1)%7)
        name=title(k)
        detail=x['education']+'，'+str(x['age'])+'岁，意向'+k+'，'+x['major']
        plans=assessment(detail,allow_samples=True)
        item=add(74,'已确认',plans=plans,batch=batch,channel=x['channel'],version=BATCH,number=i,source='模拟 · '+x['alias'])
        fields=dict(alias=x['alias'],channel=x['channel'],title=name,item=item,contact='',country=k)
        prospect=add(64,'已认领',**fields,suggest='staff',phone='',note='')
        phase=x['state']
        final={'closed':stamp.date().isoformat()} if phase!='跟进中' else {}
        if phase=='流失':final['reason']=('预算不足','申请时间推迟','选择其他方案')[i%3]
        lead=add(7,phase,**fields,prospect=prospect,callable=False,last='已核对方向 · '+x['major'],**final)
        add(8,'已记录',lead=lead,detail='模拟咨询 · '+detail)
        if phase=='签约':add(65,'正式',lead=lead,title=name,origin=prospect,country=k)
        if phase!='跟进中':add(71,phase,lead=lead,channel=x['channel'],won=phase=='签约')
    for t,entries in pending.items():insert_many(c,t,entries)
    return len(pending[7])

if __name__=='__main__':export_csv()
