"""Synthetic data only. Refuse connections outside the isolated test instance."""
from tests.fixtures.fixture_generator import generate,assert_counts,rid
from backend.operations import *
from collections import defaultdict
import csv,sys

def build(t,i,key):
    user='sample%02d'%i
    role=['staff','student','care','manager','school'][i%5]
    day0=day(-((50-i)*35//49))
    phase=['签约','流失','签约','跟进中','流失'][i%5]
    project=PRODUCTS[i%5][1]
    channel=['开放日','官网','转介绍'][i%3]
    info=dict(title=f'{tables[t-1]} · 样例{i:02d}',synthetic=True)
    refs={6:{'identity':32},7:{'prospect':64,'item':74},8:{'lead':7},10:{'identity':32},11:{'session':10},14:{'event':13},
          16:{'studentId':15},17:{'studentId':15},18:{'studentId':15},19:{'profile':18},20:{'case':75},21:{'studentId':15},22:{'application':40},
          25:{'target':17},30:{'studentId':15},31:{'topic':25},33:{'org':3,'user':2},34:{'membership':33},35:{'target':44},36:{'target':44},
          37:{'item':74},38:{'session':10,'document':9},39:{'session':10},40:{'studentId':15},41:{'deadline':30},43:{'organization':42},
          44:{'organization':42},45:{'order':44},46:{'order':44},47:{'order':44,'standard':46},48:{'fee':47},49:{'order':44},50:{'order':44,'milestone':49},
          51:{'order':44},52:{'groupId':51,'studentId':15},53:{'groupId':51},54:{'session':53,'enrollment':52},55:{'enrollment':52},
          56:{'order':44},57:{'trip':56},58:{'order':44},59:{'entry':58},60:{'entry':58},61:{'order':44},62:{'stop':57},63:{'order':44},
          64:{'item':74},65:{'lead':7,'origin':64},66:{'prospect':64},67:{'prospect':64},69:{'session':10},71:{'lead':7},72:{'document':9},74:{'batch':73},75:{'session':10}}
    for name,table in refs.get(t,{}).items():
        info[name]=key(table,i)
    state={2:'停用',7:phase,8:'已记录',9:'已发布',12:'上架',13:'开放',14:'已报名',17:'待审批',19:'已记录',20:'待介入',
        21:['待处理','已结案','处理中'][i%3],23:'已提交',25:'待办',26:'已生成',27:'暂停',30:'已发布',31:'未读',36:'待投递',44:'办理中',46:'已审核',47:'核验通过',64:'已认领',65:'历史' if phase!='签约' else '正式',67:'已授权',70:'历史',73:'原件已清理',74:'已确认',75:'待介入'}.get(t,'有效')
    content={
       1:dict(role=role),2:dict(role=role,team='演示组',special=project,contact='站内联系'),3:dict(team='示例组'),4:dict(weights=[40,30,20,10]),
       5:dict(channel=channel),6:dict(interest=project),7:dict(title=project,channel=channel,alias=user,closed=day0 if phase!='跟进中' else '',reason='预算不足' if phase=='流失' else '',callable=False),
       8:dict(detail='确认材料清单'),9:dict(detail=project+' 仅供测试',scope='员工',until=day(5),source='合成'),
       10:dict(agent='客服'),11:dict(text='怎样准备材料'),12:dict(group=PRODUCTS[i%5][0],special=project),13:dict(cap=5,joined=1,due=day(5),location='线上'),14:dict(due=day(5)),
       15:dict(className='模拟班'),16:dict(score=50+i,subject='口语'),17:dict(due=day(2),detail='事假'),18:dict(latest='学业压力',count=1),
       19:dict(tag='学业压力',score=1+i%5),20:dict(subject=user,level='关注'),21:dict(category='教学服务',detail='课程安排',first=2,star=4 if i%3==1 else None),
       22:dict(detail='审核材料'),23:dict(team='演示组',detail='完成咨询。明日回访。风险待协助'),24:dict(detail='入职须知'),25:dict(due=day(1)),
       26:dict(kind='员工日报',sections=[[['项目','数值'],['记录',1]]],start=day0,end=day0,detail='模拟摘要'),27:dict(kind='员工日报'),28:dict(intent='课程'),
       29:dict(country='新加坡'),30:dict(due=day(2)),32:dict(alias=user),34:dict(scope='本人'),35:dict(action='查询'),36:dict(kind='新订单'),38:dict(sources=[key(9,i)]),
       39:dict(intent=project),40:dict(stage='申请'),41:dict(due=day(1)),42:dict(region='示例地区'),43:dict(contact='站内联系'),44:dict(group='智慧教育',step=0,next='需求确认',history=[]),
       45:dict(participant=user),46:dict(author=user,currency='CNY',amount=100+i,year=day0[:4],due=day(30)),47:dict(currency='CNY',amount=100+i,year=day0[:4],due=day(30)),
       48:dict(result='核验通过'),49:dict(step=1),50:dict(result='通过'),51:dict(cap=20),52:dict(student=user),53:dict(due=day(2)),54:dict(present=True),55:dict(result='完成'),
       56:dict(destination='研学基地'),57:dict(position=1),58:dict(team=user),59:dict(member=user),60:dict(score=50+i),61:dict(seats=20),62:dict(checked=True),63:dict(asset='实训设备'),
       64:dict(channel=channel,phone='',suggest='sample05',alias=user,contact='',note=''),66:dict(assignee=user),67:dict(scope='模拟许可'),68:dict(order=[2,3,1,0]),
       69:dict(stage='输入',agent='客服'),70:dict(weights=[40,30,20,10]),71:dict(channel=channel,won=phase=='签约'),72:dict(version=i),73:dict(count=1,format='txt',expires=day0,object=''),
       75:dict(subject=user)}
    if t in (37,74):
        info.update(plans=assessment(f'{16+i%20}岁 高中毕业 德语A2 '+project),version='fixture',source='模拟材料',number=i,channel=channel)
    info.update(content.get(t,{}))
    ref={2:user,7:key(64,i),14:key(13,i)+user,65:key(7,i),66:key(64,i),67:key(64,i),71:key(7,i)}.get(t,key(t,i))
    return user,state,info,ref

def workflow_checks(c):
    from backend.dialogue import controlled
    for name,role in [('mx_demo_care','care'),('mx_demo_learner','student'),('mx_demo_worker','staff')]:
        put(c,2,name,'启用',dict(role=role,title=name,teacher='mx_demo_care',team='模拟业务组'),name)
    teacher='mx_demo_care';student_name='mx_demo_learner';worker='mx_demo_worker'
    lead=qualify(c,worker,'staff',dict(alias='示例学员',interest='德国双元制',channel='开放日',consent=True))
    x=sales(c,worker,'staff','claim',lead)['id']
    sales(c,worker,'staff','follow',dict(id=x,detail='材料已登记'))
    assert '材料已登记' in controlled(c,worker,'staff','查一下示例学员的最近跟进记录')[0]
    sales(c,worker,'staff','finish',dict(id=x,status='签约',detail='模拟签约'))
    assert fetch(c,65,ref=x)['state']=='正式'
    draft=service(c,worker,'staff','daily',dict(detail='完成回访。明天复核。'))
    service(c,worker,'staff','submit',draft)
    assert '完成回访' in controlled(c,worker,'staff','我的日报')[0]
    request=service(c,student_name,'student','leave',dict(due=day(1),detail='考试'))
    service(c,teacher,'care','approve',dict(request,status='批准',detail='模拟批准'))
    assert fetch(c,17,request['id'])['state']=='批准'
    issue=service(c,student_name,'student','complaint',dict(detail='申请进度反馈'))
    service(c,teacher,'care','reply',dict(issue,status='待评价',detail='已反馈'))
    service(c,student_name,'student','rate',dict(issue,star='5'))
    assert fetch(c,21,issue['id'])['state']=='已结案'
    grade=service(c,teacher,'care','grade',dict(student=student_name,title='数学',detail='87分'))
    assert '87分' in controlled(c,teacher,'care','查一下mx_demo_learner的数学成绩')[0]
    service(c,teacher,'care','remove',dict(grade,kind='grade'))
    assert '87分' not in controlled(c,teacher,'care','查一下mx_demo_learner的数学成绩')[0]
    print('MySQL: prospect, follow-up, conversion, daily, leave, grade, complaint and scoped SQL passed.')

def main():
    if env('DB_PORT')!='23975' or LOCAL_DEMO:raise RuntimeError('需要独立造数实例')
    db=connect()
    try:
        with db.cursor() as c:
            c.execute("SELECT @@port port, @@datadir folder")
            meta=c.fetchone()
            if meta['port']!=23975 or not meta['folder'].replace(chr(92),'/').rstrip('/').endswith('/lab63/mysql-data'):
                raise RuntimeError('非本轮测试库')
            db.select_db('mx_fixture')
            for t in range(1,76):c.execute(ddl(t))
            if '--insert' in sys.argv:
                for t in range(1,76):
                    c.execute(f'SELECT 1 FROM {tbl(t)} LIMIT 1')
                    if c.fetchone():raise RuntimeError('表非空，禁止重写')
                items=list(generate(tables,build,now()))
                assert_counts(items)
                for table in range(1,76):
                    c.executemany(f'INSERT INTO {tbl(table)}(rid,owner,state,data,refkey,created,updated) VALUES (%s,%s,%s,%s,%s,%s,%s)',
                      [(pk,o,s,js(d),ref,stamp,stamp) for t,i,pk,o,s,d,ref,stamp in items if t==table])
                db.commit()
            results=[]
            for t,name in enumerate(tables,1):
                c.execute(f'SELECT * FROM {tbl(t)}')
                items=c.fetchall()
                assert len(items)==50 and {x['rid'] for x in items}=={rid(t,i) for i in range(1,51)}
                for x in items:
                    assert json.loads(x['data'])['synthetic'] is True
                results.append([t,name,len(items),len({x['rid'] for x in items})])
            c.execute('select count(*) n from information_schema.referential_constraints where constraint_schema=database()')
            assert c.fetchone()['n']==0
            c.execute('SELECT count(*) n FROM crm_lead l JOIN intake_item a ON a.rid=l.data->>\'$.item\' JOIN intake_batch b ON b.rid=a.data->>\'$.batch\'')
            assert c.fetchone()['n']==50
            tune(c,'manager','manager',{})
            for kind in ['员工日报','员工周报','客户经营分析','学生关怀周报','投诉处理周报','综合报告']:
                assert report(c,'manager','manager',dict(kind=kind,start=day(-35),end=day()))['sections']
            workflow_checks(c)
            db.rollback()
            for t in range(1,76):
                c.execute(f'SELECT count(*) n FROM {tbl(t)}')
                assert c.fetchone()['n']==50
            path=cfg.parent/'mysql-counts.csv'
            with path.open('w',encoding='utf-8-sig',newline='') as fp:
                csv.writer(fp).writerows([['编号','表名','行数','唯一主键']]+results)
            print('MySQL: 75 x 50, 3750 rows, zero FK, 50 matched leads. Weight and report smoke writes rolled back.')
    finally:db.close()
if __name__=='__main__':main()
