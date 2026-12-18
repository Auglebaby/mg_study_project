from backend.periods import closed_period

from backend.operations import report
from backend.business import allowed, BOSS, put, fetch, must, rows, change, field, require, now, notify, transaction, audit

FREQUENCIES={'员工日报':'daily','员工周报':'weekly','学生关怀周报':'weekly','投诉处理周报':'weekly','客户经营分析':'weekly','综合报告':'weekly'}

def manage(c,user,role,op,data):
    allowed(role,BOSS)
    if op=='report_open':
        return must(c,26,field(data,'id',24))
    if op=='subscribe':
        kind=field(data,'kind',30)
        require(kind in FREQUENCIES,'报告模板无效')
        key=user+':'+kind
        existing=fetch(c,27,ref=key,lock=True)
        if existing:
            if existing['state']!='启用':change(c,27,existing,'启用')
            return {'id':existing['rid'],'message':'订阅已启用'}
        rid=put(c,27,user,'启用',dict(title=kind,kind=kind),key)
        return {'id':rid,'message':'已订阅，系统每小时检查一次'}
    sub=must(c,27,field(data,'id',24),['启用'])
    require(sub['owner']==user,'只能管理自己的订阅',403)
    if op=='unsubscribe':
        change(c,27,sub,'暂停')
        return {'message':'已暂停订阅'}
    return generate(c,sub)

def generate(c,sub):
    user=sub['owner']
    account=fetch(c,2,ref=user,lock=True)
    if not account or account['state']!='启用' or account['role'] not in BOSS:
        change(c,27,sub,'暂停')
        return {'message':'账号已停用或权限变化'}
    kind=sub['kind']
    start,end=closed_period(now().date(),FREQUENCIES[kind])
    if sub.get('period')==end:return {'message':'本期已生成，无需重复生成'}
    output=report(c,user,account['role'],dict(kind=kind,start=start,end=end))
    change(c,27,sub,d=dict(period=end,report=output['rid']))
    notify(c,user,'订阅报告已生成 · '+output['title'],output['rid'])
    audit(c,user,'订阅生成',output['rid'])
    return {'message':'报告已生成','id':output['rid']}

def deliver():
    with transaction() as c:
        pending=[x['rid'] for x in rows(c,27,state='启用',limit=None)]
    for rid in pending:
        try:
            with transaction() as c:
                sub=fetch(c,27,rid,lock=True)
                if sub and sub['state']=='启用':generate(c,sub)
        except Exception as error:
            print('report schedule:',type(error).__name__,flush=True)
