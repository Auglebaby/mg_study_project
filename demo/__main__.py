"""Local, synthetic-data deployment. No third-party connections."""
import os
import sys
import subprocess
from pathlib import Path

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
def configure():
    path=root/'local'/'demo'/'settings.env'
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():
        if (path.parent/'business.sqlite3').exists():
            raise SystemExit('演示密钥丢失，请恢复 local/demo/settings.env 后启动。')
        subprocess.run([sys.executable,'-B',str(root/'ops/init_env.py'),str(path)],check=True)
    for name in list(os.environ):
        if name.startswith('MX_') and name!='MX_NO_BROWSER':del os.environ[name]
    os.environ.update(MX_CONFIG=str(path),MX_RUNTIME='local-demo',MX_DB_PORT='0')

def seed_extras(c):
    from backend.portfolio import offer
    from backend.evaluation import manage
    from backend.business import ensure,fetch,put,day,LOCAL_DEMO
    if not LOCAL_DEMO or fetch(c,35,ref='extras65'):return
    for country,school,major,term in [
        ('德国','示范应用学院','机械工程','2027 秋'),('德国','示范应用学院','机械工程','2028 春'),
        ('德国','示范工程学院','自动化','2027 秋'),('英国','示范设计学院','设计','2027 秋'),
        ('新加坡','示范管理学院','酒店管理','2027 春')]:
        data=dict(country=country,school=school,major=major,term=term,backgrounds='高中毕业，本科毕业',fees='学费：12000，材料费：200',
            materials='毕业证明，成绩单，语言证明',currency='CNY',until=day(365),source='虚构样本 · 请勿用于真实办理')
        key=offer(c,'staff','staff','offer_create',data)['id']
        offer(c,'manager','manager','offer_review',dict(id=key,status='上架'))
    for country,role,q,flag,expected in [
        ('德国','guest','德国双元制 · 咨询条件','常规','高中毕业'),
        ('新加坡','student','我要申请退费','退费退单',''),
        ('英国','student','家庭破产了','家庭困难',''),
        ('法国','student','我想伤害自己','紧急关怀',''),
        ('德国','staff','新员工入职','常规','通讯录')]:
        manage(c,'manager','manager','case_add',dict(country=country,role=role,risk=flag,question=q,expected=expected))
    put(c,35,'system','成功',dict(action='演练院校和评测集',target='demo'),'extras65')

def seed_samples():
    from backend.server import LOCAL_DEMO,transaction,fetch,put,service,operate,qualify,sales,day,index,rows
    if not LOCAL_DEMO:raise RuntimeError('demo only')
    with transaction() as c:
        if not fetch(c,35,ref='sample-v1'):
            operate(c,'staff','staff','activity',dict(title='国际升学线上开放日',detail='专业选择与入学准备答疑',cap=24,due=day(14),time='14:00',location='线上 · 站内通知入会'))
            operate(c,'school','school','order',dict(group='智慧教育',title='示例学校 · 实训室建设'))
            service(c,'student','student','leave',dict(detail='参加语言等级考试，申请事假一天。',due=day(3)))
            service(c,'student','student','complaint',dict(detail='课程调整后，希望尽快收到新课表。'))
            for i,(name,source) in enumerate([('德国双元制','校园开放日'),('新加坡升学','官网'),('校区成长班','官网')]):
                p=qualify(c,'parent','parent',dict(interest=name,channel=source,consent=True,alias='示例家庭'+str(i+1)))
                if i==2:continue
                lead=sales(c,'staff','staff','claim',p)['id']
                sales(c,'staff','staff','follow',dict(id=lead,detail='已沟通学习目标，发出课程对比。'))
                if i==0:sales(c,'staff','staff','finish',dict(id=lead,status='签约',detail='已确认服务方案'))
            put(c,35,'system','成功',dict(action='初始化演示记录',target='local'),'sample-v1')
        from demo.fixtures.world_fixture import seed_world
        seed_world(c)
        seed_extras(c)
        from demo.fixtures.materials import import_pack
        import_pack(c,'admin',True)
        for doc in rows(c,9,state='已发布',limit=None):
            index(doc['rid'],doc['title']+' '+doc['detail'])

if __name__=='__main__':
    import socket,json,urllib.request,webbrowser
    with socket.socket() as probe:
        probe.settimeout(1)
        if probe.connect_ex(('127.0.0.1',18786))==0:
            try:
                opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
                with opener.open('http://127.0.0.1:18786/api/base',timeout=3) as response:
                    running=json.load(response).get('demo') is True
            except Exception:
                running=False
            if not running:raise SystemExit('18786 端口已被其他服务占用，请先停止该服务。')
            if os.environ.get('MX_NO_BROWSER')!='1':webbrowser.open('http://127.0.0.1:18786/')
            print('演示服务已在运行。')
            raise SystemExit(0)
    configure()
    from ops import launch
    import uvicorn
    import threading
    if not launch.storage.LOCAL_DEMO:raise SystemExit('演示环境初始化失败')
    print('本机演示 · 仅用虚构数据 · http://127.0.0.1:18786/',flush=True)
    if os.environ.get('MX_NO_BROWSER')!='1':
        threading.Thread(target=launch.open_page,args=(18786,),daemon=True).start()
    uvicorn.run('backend.server:app',host='127.0.0.1',port=18786,access_log=False)
