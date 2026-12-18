"""Local-only examples. Existing user records are never overwritten."""
def populate(c):
    from backend.business import LOCAL_DEMO,put,fetch,day,seal,require
    from backend.portfolio import offer
    from backend.destinations import CORE,TRACKS
    require(LOCAL_DEMO,'只允许在隔离的本地库中执行',403)
    key='campus-50-v1'
    if fetch(c,35,ref=key):return 0
    put(c,35,'system','完成',dict(action='扩充虚构样本',target=key),key)
    majors={'德国':['机械设计','智能制造','应用信息学'],'新加坡':['数字商务','酒店管理','数据分析']}
    lesson=['择校工作坊','申请材料答疑','专业方向交流','行前准备讲座','校园开放日']
    schools=['星桥应用学院','林川理工学院','青屿大学','岚山学院','白桦人文学院']
    for country_index,country in enumerate([*CORE,*TRACKS]):
        choices=majors[country] if country in majors else TRACKS[country][1:]
        for session in range(5):
            i=country_index*5+session
            major=choices[session%len(choices)]
            term=f"{day(365)[:4]} "+('春' if session%2==0 else '秋')
            fields=dict(country=country,school=schools[session]+'（虚构）',major=major,term=term,
                        backgrounds='高中毕业，本科毕业',fees=f'课程费：{8000+250*i}，材料费：{120+10*session}',
                        materials='毕业证明，语言证明，成绩单',currency='CNY',until=day(300+i),
                        source='虚构样本 · 金额及学校信息仅供本地测试')
            rid=offer(c,'staff','staff','offer_create',fields)['id']
            offer(c,'manager','manager','offer_review',dict(id=rid,status='上架'))
            put(c,13,'staff','开放',dict(title=country+' · '+lesson[session]+'（模拟）',
                time=['09:30','14:00','16:30'][i%3],due=day(i+3),detail=major+'方向 · '+term+'入学季',
                cap=16+4*(i%7),joined=0,location='线上会议室' if i%2 else '本地校区',mode='站内报名',synthetic=True))
            prospect=put(c,64,'school','可认领',dict(alias='虚构咨询 '+str(i+1),title=country+' · '+major,
                channel=['活动','官网','转介绍','合作机构'][i%4],suggest='staff',item='',phone='',contact='',note=seal('仅站内联系'),synthetic=True))
            put(c,67,'school','未授权',dict(prospect=prospect,scope='站内联系',synthetic=True),prospect)
    return 50

if __name__=='__main__':
    from demo.__main__ import configure
    configure()
    from backend.storage import transaction
    with transaction() as c:
        print('新增院校版本、活动、待认领咨询各',populate(c),'条')
