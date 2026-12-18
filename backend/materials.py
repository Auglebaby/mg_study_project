"""Demo-only curated material and approval queue for new policy snapshots."""
from backend.business import *
EXTRA=[
('语言培训与背景提升','先核对目标院校、现有语言成绩与申请时间。可在咨询时选择语言准备、实践经历梳理或项目背景评估，具体开课以顾问核实为准。','公共'),
('校区分布与成功案例','目前没有可公开核实的校区清单或授权个案。可以告知意向城市和项目，请顾问核实。','公共'),
('申请流程怎么走','先核实学籍和目标，再评估语言与专业，准备材料并由顾问核对，最后按院校要求递交。','公共'),
('如何查询费用','在业务办理中查看已审核的学年、币种和费用明细。缴费由人工核验，系统不收款。','公共'),
('退费政策是什么','退款条件取决于所签合同和履约阶段，可携带订单编号申请人工核对。这里不作退款承诺。','公共'),
('新人如何申请设备','先向部门确认领用清单，凭入职资料向行政登记。故障请通过 IT 服务台登记。','员工'),
('日报如何提交','在我的日报保存草稿，核对工作产出和风险后提交，主管可在日报汇总内查阅。','员工'),
('境外就医与保险','先核实学校和保险机构的服务网络，携带保险凭据并保留票据。紧急情况请优先联系当地紧急服务。','学员'),
('境外交通出行','出发前查阅当地运营机构时刻表，确认最后一班车和换乘站，保留返程路线。','学员'),
('紧急求助与证件遗失','优先转移至安全地点，按所在地官方指引联系紧急服务或当地警方，并联系校方及领事服务。','学员'),
('硕博升学规划','结合学位证明、专业背景与语言成绩核对申请条件。研究型项目另需准备研究方向及导师匹配资料。','学员')]
def documents():
    source=ROOT/'database/demo_material.json'
    items=json.loads(source.read_bytes()) if source.exists() else []
    return items+[dict(title=q,detail=a,scope=s,source='服务问答') for q,a,s in EXTRA]

def import_pack(c,actor,live=False):
    require(not live or LOCAL_DEMO,'正式环境必须人工发布',403)
    count=0
    for doc in documents():
        key='material:'+digest(js(doc))
        if fetch(c,9,ref=key):continue
        state='已发布' if live else '待审核'
        policy='政策' in doc['source']
        faq=doc['source'] in ('服务问答','企业 FAQ')
        meta=dict(doc,until=day(30),policy=policy,faq=faq)
        rid=put(c,9,actor,state,meta,key)
        if faq:put(c,72,actor,state,dict(document=rid,version=1,title=doc['title'],scope=doc['scope']),rid)
        count+=1
    return {'message':f'新增 {count} 条资料','count':count}

def refresh(c,actor):
    data=remote('POLICY',{'op':'changes','date':day()})
    require(isinstance(data,dict) and isinstance(data.get('items'),list) and len(data['items'])<=100,'政策返回格式无效')
    count=0
    for raw in data['items']:
        require(isinstance(raw,dict),'政策格式错误')
        item={k:mask(field(raw,k,n)) for k,n in [('source',128),('title',120),('detail',2500),('version',64)]}
        item.update(until=when(raw,'until'),scope='公共',policy=True)
        require(item['until']>=day(),'资料已失效')
        k='policy:'+digest(js([item['source'],item['version'],item['title']]))
        if fetch(c,9,ref=k):continue
        put(c,9,actor,'待审核',item,k)
        count+=1
    if count:notify(c,'admin',f'新增 {count} 条政策待审核','policy')
    return {'message':f'同步 {count} 条待审政策','count':count}

def refresh_job():
    if env('POLICY'):
        with transaction() as c:refresh(c,'admin')
