"""Run inside a fresh copy. Real demo and private service data are never used."""
from pathlib import Path
import os,sys,shutil,subprocess,tempfile,time,unittest,urllib.request

def run_copy():
    import demo.__main__ as demo
    demo.configure()
    from backend import server
    from tests.integration import verify
    from backend import subscriptions
    from demo.storage.local_cache import LocalCache
    from concurrent.futures import ThreadPoolExecutor
    ROOT=server.ROOT
    verify.url='http://127.0.0.1:18780/api/'
    class Extra(unittest.TestCase):
        @unittest.skipUnless(os.getenv('TEST_WINDOWS_MEDIA')=='1','需 Windows 中文语音及 OCR 组件')
        def test_windows_media(self):
            from PIL import Image,ImageDraw,ImageFont
            import io,base64
            staff=verify.client('staff')
            s=staff('speak',dict(text='今天的工作是完成客户回访。明天提交报告。'))
            self.assertTrue(base64.b64decode(s['audio']).startswith(b'RIFF'))
            res=staff('voice',dict(base64=s['audio'],format='audio/wav'))
            self.assertIn('客户',res['text'])
            self.assertIn('计划',staff('parse_note',dict(kind='daily',text=res['text']))['detail'])
            staff('voice',dict(base64='YQ==',format='audio/wav'),503)
            a=Image.new('RGB',(700,150),'white')
            ImageDraw.Draw(a).text((22,25),'Hello 2026 Campus',font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',52),fill='black')
            for fmt in ('PNG','PDF'):
                b=io.BytesIO()
                a.save(b,fmt)
                result=staff('intake',dict(base64=verify.encoded(b.getvalue()),name='sample.'+fmt.lower(),consent=True))
                self.assertIn('OCR',result['items'][0]['source'])

        def test_audit_privacy(self):
            from backend import activity_log
            import json
            user=verify.client()
            marker='example-private-value'
            events=[['page','home','home',3],['button','go','home',4],['export','csv','home',5]]
            self.assertEqual(user('ui_events',dict(events=events))['accepted'],3)
            for invalid in ([],events*9,[['page',marker,'home',1]],[['button','go','home',-1]],[['button','go',[],0]]):
                user('ui_events',dict(events=invalid),422)
            user('login',dict(name=marker,password=marker),401)
            user('report_download',dict(id=marker),403)
            user('base?part='+marker)
            user(marker,None,404)
            for _ in range(60):
                lines=activity_log.path.read_text('utf8')
                if '"name":"other"' in lines:break
                time.sleep(.05)
            self.assertNotIn(marker,lines)
            records=[json.loads(row) for row in lines.splitlines()]
            self.assertTrue(all(set(row)=={'actor','source','kind','name','at','ms','page','status'} for row in records))
            self.assertTrue(all(row['ms']>=0 for row in records))
            self.assertTrue({('browser','button','go','observed'),('browser','page','home','observed'),
                             ('server','action','login',401),('server','query','base',200),
                             ('server','export','report_download',403),('server','query','other',404)} <=
                             {(r['source'],r['kind'],r['name'],r['status']) for r in records})

        def test_routes(self):
            from backend.intents import classify
            scenarios=[
                (False,'公司简介 语言培训 留学政策 项目对比 预约讲座 退费政策 哈喽','机构 业务 政策 推荐 活动 常见问题 闲聊'),
                (True,'请假 情绪 反馈 论文 申请进度 就医 深造','行政 关怀 反馈 考务 进度 生活 升学')]
            for student,texts,labels in scenarios:
                for q,label in zip(texts.split(),labels.split()):self.assertEqual(classify(q,student)[0],label,q)
            u=verify.client()
            for i in range(15):u('chat',dict(text='你好'))
            u('chat',dict(text='你好'),429)
            self.assertTrue(u('chat',dict(text='我想退单'))['handoff'])

        def test_world(self):
            from backend.destinations import TRACKS
            from collections import Counter
            from demo.fixtures.world_fixture import seed_world
            with server.transaction() as c:self.assertEqual(seed_world(c),0)
            g=verify.client()
            self.assertEqual(len(g('base')['countries']),10)
            staff=verify.client('staff')
            for k,(lang,major,*rest) in TRACKS.items():
                res=staff('leads?batch='+urllib.parse.quote(k))
                self.assertEqual(Counter(x['state'] for x in res['leads'] if x.get('synthetic')),{'跟进中':25,'签约':15,'流失':10})
                self.assertEqual(len(res['customers']),15)
                self.assertEqual(len(res['follow']),50)
                entry=g('intake',dict(text='高中毕业，'+major,destination=k,consent=True))['items'][0]['plans'][0]
                self.assertTrue(entry['synthetic'])
                self.assertEqual(entry['special'],major)
                self.assertIn(k,g('chat',dict(text=k+'留学有哪些项目'))['answer'])
            g('intake',dict(text='英国高中毕业',destination='日本',consent=True),422)
            g('intake',dict(text='高中毕业',destination='未知',consent=True),422)
            self.assertIn('虚构',g('chat',dict(text='澳洲签证政策'))['answer'])
            self.assertIn('日本',g('chat',dict(text='日本活动'))['activities'][0]['title'])
            self.assertEqual([x['country'] for x in server.assessment('本科毕业，考虑日本和法国，不考虑韩国')],['日本','法国'])
            self.assertEqual(len(server.assessment('18岁 高中毕业 德语B1')),2)
            self.assertTrue(server.assessment('英国本科毕业',allow_samples=False)[0]['unavailable'])

        def test_c2_tracks(self):
            from backend.matching import OPTIONS,direction
            for title,_ in OPTIONS:self.assertEqual(direction(title),title)
            def pick(q,i):return next(x for x in server.assessment(q) if i in x['title'])
            for age in [17,18,35,36]:
                plan=pick(f'{age}岁 中技毕业 德语A2 软件开发','德国')
                self.assertEqual(plan['status']=='可咨询',18<=age<=35)
            self.assertNotEqual(pick('18岁 35岁 高中毕业 德语A2','德国')['status'],'可咨询')
            self.assertIn('酒店',pick('17岁 技校在读 酒店','新加坡')['plus'])
            self.assertNotEqual(pick('16岁 技校在读','新加坡')['status'],'可咨询')
            self.assertIn('不符',pick('19岁 中技毕业 德语B1 不去新加坡 不考虑德国','德国')['status'])

        def test_c3_knowledge(self):
            visitor,staff,admin=verify.client(),verify.client('staff'),verify.client('admin')
            for text,expected in [('公司介绍','星湾'),('退费政策是什么','合同'),('校区分布','核实'),('德国留学政策','复核'),('申请流程怎么走','材料'),('语言培训与背景提升','目标院校')]:
                answer=visitor('chat',dict(text=text))
                self.assertIn(expected,answer['answer'])
                self.assertTrue(answer['sources'],text)
            self.assertNotIn('会议室预订',visitor('chat',dict(text='会议室预订'))['sources'])
            self.assertIn('会议室预订',staff('chat',dict(text='会议室预订'))['sources'])
            self.assertIn('事业部',staff('chat',dict(text='部门职能'))['answer'])
            self.assertEqual(len(staff('team')['org']),5)
            staff('message',dict(id='student',detail='非员工'),422)
            staff('message',dict(id='manager',detail='站内联系用例'))
            self.assertTrue(any('站内联系用例' in x['title'] for x in verify.client('manager')('base')['notices']))
            self.assertEqual(admin('material_pack',{})['count'],0)
            admin('policy_refresh',{})
            self.assertEqual(admin('policy_refresh',{})['count'],0)
            self.assertTrue(any(x.get('policy') and x['state']=='待审核' for x in admin('admin')['docs']))
            visitor('policy_refresh',{},403)
            self.assertNotIn('材料更新示例 · 申请清单',visitor('chat',dict(text='材料更新示例'))['sources'])

        def test_c3_signup(self):
            staff,customer=verify.client('staff'),verify.client('parent')
            event=dict(title='预约说明会',cap='1',detail='测试预约',due=server.day(6),location='线上会议',time='15:00')
            staff('activity',dict(event,time='25:00'),422)
            rid=staff('activity',event)['id']
            item=next(x for x in customer('chat',dict(text='想参加开放日'))['activities'] if x['id']==rid)
            self.assertIn('线上会议',item['detail'])
            self.assertIn('15:00',item['detail'])
            customer('book',dict(id=rid))
            customer('book',dict(id=rid),409)
            self.assertTrue(any(x['event']==rid for x in staff('events')['bookings']))

        def test_c4_structured(self):
            staff=verify.client('staff')
            note=dict(text='新增客户 小林，来自校友，意向德国，电话 13800000000',kind='prospect')
            verify.client()('parse_note',note,403)
            values=staff('parse_note',note)
            self.assertEqual(values,dict(alias='小林',channel='校友',interest='德国',phone='13800000000'))
            rid=staff('claim',staff('prospect',dict(values,consent=True)))['id']
            staff('follow',dict(id=rid,detail='已核对意向'))
            self.assertIn('已核对意向',staff('chat',dict(text='帮我查一下小林的最近跟进记录'))['answer'])
            self.assertNotIn('已核对意向',staff('chat',dict(text='帮我查一下其他人的最近跟进记录'))['answer'])
            staff('leadedit',dict(id=rid,title='德国升学'))
            staff('finish',dict(id=rid,status='已归档',detail='验证结束'))
            d=staff('parse_note',dict(text='拜访学校，完成面谈。存在延期风险。明天提交合同',kind='daily'))
            for k in ('进展','产出','风险','计划'):self.assertIn(k,d['detail'])
            dr=staff('daily',d)['id']
            staff('remove',dict(kind='daily',id=dr))
            staff('submit',dict(id=dr),409)

        def test_c5_refresh(self):
            s=verify.client('student')
            s('sync',dict(source='SIS',student='other'),403)
            self.assertIn('论文截止',s('chat',dict(text='我的DDL'))['answer'])
            self.assertIn('文书审核',s('chat',dict(text='文书进度'))['answer'])
            for source in ('CRM','SIS'):
                s('sync',dict(source=source))
                self.assertIn('0 项',s('sync',dict(source=source))['message'])
            self.assertIn('签证办理',s('chat',dict(text='申请进度'))['answer'])
            rid=s('study')['deadlines'][0]['rid']
            s('reminder',dict(id=rid,due=server.day(50)),422)
            s('reminder',dict(id=rid,due=server.day(-1)),422)
            for n in (1,2):s('reminder',dict(id=rid,due=server.day(n)))
            self.assertEqual(1,sum(bool(x.get('custom')) for x in s('base')['tasks']))
            self.assertIn('交通',str(s('chat',dict(text='境外交通出行'))['sources']))
            self.assertTrue(s('chat',dict(text='我想读研'))['offer'])
            s('mood',dict(detail='考试压力很大，最近失眠'))
            self.assertNotIn('score',s('help')['mood'][0])
            self.assertEqual(next(x['score'] for x in verify.client('care')('help')['care'] if x['student']=='student'),2)
            self.assertTrue(s('chat',dict(text='家里破产了'))['handoff'])
            self.assertTrue(any(x.get('reason')=='家庭困难' and x.get('level') for x in verify.client('care')('base')['alerts']))

        def test_c45_assigned(self):
            admin=verify.client('admin')
            import secrets
            password=secrets.token_urlsafe(24)
            def make(role,name,title,teacher='care'):
                admin('account',dict(role=role,name=name,title=title,teacher=teacher,team='测试',special='示例',password=password))
                client=verify.client()
                client('login',dict(name=name,password=password))
                return client
            teacher=make('care','othercare','老师乙')
            s=make('student','otherstudent','小周','othercare')
            rid=s('leave',dict(due=server.day(1),detail='事假'))['id']
            self.assertEqual(teacher('base')['pending']['待审批'],1)
            approval=dict(id=rid,status='批准',detail='通过')
            verify.client('care')('approve',approval,403)
            self.assertEqual(teacher('chat',dict(text='同意小周同学的请假申请'))['proposal']['id'],rid)
            teacher('approve',approval)
            teacher('approve',approval,409)
            self.assertTrue(any('请假已批准' in x['title'] for x in s('base')['notices']))
            gid=teacher('grade',dict(student='otherstudent',title='德语',detail='89 分'))
            outside=verify.client('care')
            self.assertNotIn('89 分',str(outside('study')['grades']))
            outside('grade',dict(student='otherstudent',title='德语',detail='异常'),403)
            self.assertNotIn('89 分',outside('chat',dict(text='查一下小周的德语成绩'))['answer'])
            self.assertIn('89 分',teacher('chat',dict(text='查一下小周的德语成绩'))['answer'])
            self.assertNotIn('89 分',teacher('chat',dict(text='查一下小周的英语成绩'))['answer'])
            cid=s('complaint',dict(detail='事情很长。此前有过沟通。签证材料没有收到。希望尽快解决。'))['id']
            self.assertIn('签证',s('help')['complaint'][0]['summary'])
            self.assertEqual(teacher('chat',dict(text='把小周同学的投诉状态更新为已跟进'))['proposal']['id'],cid)
            teacher('reply',dict(id=cid,status='待评价',detail='已处理'))
            self.assertTrue(any('投诉已解决' in x['title'] for x in s('base')['notices']))
            s('rate',dict(id=cid,star='5'))
            teacher('edit',dict(kind='grade',id=gid['id'],detail='90 分'))
            teacher('remove',dict(kind='grade',id=gid['id']))
            self.assertFalse(s('study')['grades'])
            issue=s('complaint',dict(detail='我要退费'))['id']
            self.assertTrue(any(x.get('reason')=='退费退单' for x in teacher('base')['alerts']))
            s('edit',dict(kind='complaint',id=issue,detail='更正为申请进度问题'))
            s('remove',dict(kind='complaint',id=issue))
            self.assertFalse(any(x['rid']==issue for x in s('help')['complaint']))

        def test_mood_threshold_and_late(self):
            from backend.maintenance import run
            import datetime as dt
            with server.transaction() as c:
                for i in range(5):
                    name='synthetic'+str(i)
                    server.put(c,19,name,'已记录',dict(tag='陪伴需求',score=2,detail='想家'))
                    server.put(c,30,name,'已发布',dict(title='期末考试',due=server.day()))
                issue=server.put(c,21,'student','待处理',dict(title='逾期样例',detail='未处理'))
                c.execute('UPDATE student_feedback_ticket SET created=%s WHERE rid=%s',(server.now()-dt.timedelta(hours=49),issue))
            run()
            run()
            m=verify.client('manager')
            self.assertEqual(1,sum(t.get('target')==issue for t in m('base')['tasks']))
            rep=m('report',dict(kind='学生关怀周报',start=server.day(-6),end=server.day()))
            self.assertIn('考试周',str(rep['sections']))
            self.assertIn('陪伴需求',str(rep['sections']))
            self.assertNotIn('synthetic',str(rep['sections']))

        def test_c6_indicators(self):
            manager=verify.client('manager')
            for kind,labels in [('客户经营分析',['客群中心','上年同期','签约路径']),('员工日报',['关键产出','后续计划']),('投诉处理周报',['同比增减','平均评分','状态 · ']),('学生关怀周报',['隐藏'])]:
                report=manager('report',dict(kind=kind,start=server.day(-6),end=server.day()))
                for label in labels:self.assertIn(label,str(report['sections']))

        def test_demo_isolation(self):
            self.assertTrue(server.LOCAL_DEMO)
            self.assertEqual(server.env('MODELS'),'')
            self.assertEqual(server.env('SIS'),'')
            self.assertTrue(all(server.readiness().values()))
            with server.transaction() as c:
                c.execute("SELECT name FROM sqlite_master WHERE type='table'")
                self.assertEqual(len(c.fetchall()),75)
                for table in server.tables:
                    c.execute('PRAGMA foreign_key_list('+table+')')
                    self.assertEqual(c.fetchall(),[])
            demo.seed_samples()
            self.assertEqual(len(verify.client('school')('orders')['orders']),1)

        def test_updated_assets_reload(self):
            import gzip
            file=ROOT/'web'/'app.js'
            original=file.read_bytes()
            def request(encoding,tag=''):
                url='http://127.0.0.1:18780/assets/app.js'
                req=urllib.request.Request(url,headers={'Accept-Encoding':encoding,'If-None-Match':tag})
                with urllib.request.urlopen(req,timeout=5) as r:
                    data=r.read()
                    if encoding=='gzip':data=gzip.decompress(data)
                    return r.headers['ETag'],data
            tags={enc:request(enc)[0] for enc in ('identity','gzip')}
            try:
                changed=original+b'\n// test updated assets\n'
                file.write_bytes(changed)
                for enc,tag in tags.items():
                    next_tag,data=request(enc,tag)
                    self.assertNotEqual(next_tag,tag)
                    self.assertEqual(data,changed)
                    with self.assertRaises(urllib.error.HTTPError) as hit:
                        request(enc,next_tag)
                    self.assertEqual(hit.exception.code,304)
            finally:
                file.write_bytes(original)
            self.assertEqual(request('identity')[1],original)
        def test_cache(self):
            now=[0];cache=LocalCache(lambda:now[0])
            cache.setex('a',5,'first')
            now[0]=4;cache.setex('a',4,'second')
            now[0]=6;self.assertEqual(cache.get('a'),'second')
            now[0]=8;self.assertIsNone(cache.get('a'))
            with ThreadPoolExecutor(8) as pool:list(pool.map(cache.incr,['k']*4000))
            self.assertEqual(cache.get('k'),4000)
            cache.expire('k',10);cache.incr('k')
            now[0]=18;self.assertIsNone(cache.get('k'))

        def test_knowledge(self):
            admin=verify.client('admin')
            data=dict(title='青岚实验课',name='demo.txt',scope='员工',until=server.day(5),
                      base64=verify.encoded('青岚实验课由研学老师提前准备器材。'.encode()))
            verify.client('student')('knowledge_import',data,403)
            self.assertEqual(admin('knowledge_import',data)['added'],1)
            self.assertEqual(admin('knowledge_import',data)['added'],0)
            item=next(x for x in admin('admin')['docs'] if x['title']==data['title'])
            def visible(scope):
                return any(x['title']==data['title'] for x in admin('knowledge_search',dict(text=data['title'],scope=scope))['items'])
            self.assertFalse(visible('员工'))
            admin('publish',dict(id=item['rid']))
            self.assertTrue(visible('员工'));self.assertFalse(visible('公共'))
            admin('publish',dict(id=item['rid']))
            self.assertFalse(visible('员工'))
            admin('knowledge_import',dict(data,base64='bad'),422)

        def test_schedule(self):
            manager=verify.client('manager')
            kind=dict(kind='员工周报')
            verify.client('staff')('subscribe',kind,403)
            sub=manager('subscribe',kind)['id']
            self.assertEqual(manager('subscribe',kind)['id'],sub)
            verify.client('admin')('unsubscribe',dict(id=sub),403)
            subscriptions.deliver()
            history=manager('reports')['history']
            actual=manager('report_open',dict(id=history[0]['rid']))
            self.assertEqual(actual['kind'],kind['kind'])
            subscriptions.deliver()
            self.assertEqual(history,manager('reports')['history'])
            manager('unsubscribe',dict(id=sub))
            manager('schedule_run',dict(id=sub),409)

        def test_registration(self):
            import secrets
            pw='A2'+secrets.token_urlsafe(18)
            admin=verify.client('admin')
            applicant=verify.client()
            name='p'+secrets.token_hex(6)
            phone='13800000001'
            applicant('sms_send',dict(phone='bad'),422)
            code=applicant('sms_send',dict(phone=phone))['code']
            applicant('sms_send',dict(phone=phone),429)
            data=dict(name=name,password=pw,title='测试申请',phone=phone,code=code)
            applicant('register',dict(data,email='a..b@example.com'),422)
            applicant('register',dict(data,code='000000' if code!='000000' else '111111'),422)
            applicant('register',dict(data,role='admin'),422)
            applicant('register',dict(data,password='short'),422)
            applicant('register',data)
            applicant('register',data,409)
            auth=dict(name=name,password=pw)
            applicant('login',dict(auth,role='student'),422)
            applicant('login',dict(auth,password='wrong'),401)
            applicant('login',auth,403)
            applicant('admin',None,403)
            row=next(x for x in admin('admin')['signups'] if x['name']==name)
            self.assertFalse(set(row)&{'hash','salt','password','factor'})
            grant=dict(status='批准',id=row['id'],role='student',version=row['version'])
            verify.client('manager')('account_review',grant,403)
            admin('account_review',dict(grant,role='admin'),403)
            admin('account_review',grant,422)
            admin('account_review',dict(grant,teacher='manager'),422)
            admin('account_review',dict(grant,teacher='care'))
            admin('account_review',dict(grant,teacher='care'),409)
            applicant('login',auth)
            self.assertEqual(applicant('base')['role'],'student')
            applicant('admin',None,403)
            applicant('account_review',grant,403)
            member=next(x for x in admin('admin')['members'] if x['name']==name)
            admin('account_review',dict(grant,version=member['version'],status='变更',role='parent'))
            applicant('study',None,401)
            applicant('base')
            applicant('login',auth)
            self.assertEqual(applicant('base')['role'],'parent')
            applicant('study',None,403)
            applicant('logout',{})
            applicant('register',dict(data,name='reuse_'+secrets.token_hex(4)),422)
            other='13800000002'
            denied=dict(data,name='r'+secrets.token_hex(6),phone=other,code=applicant('sms_send',dict(phone=other))['code'])
            applicant('register',denied)
            row=next(x for x in admin('admin')['signups'] if x['name']==denied['name'])
            admin('account_review',dict(status='驳回',id=row['id'],version=row['version']))
            applicant('login',dict(auth,name=denied['name']),401)

        def test_offline_receipts(self):
            import secrets
            user=verify.client()
            body=dict(events=[['button','go','home',4]],batch=secrets.token_hex(16),tag=user('base')['auditTag'])
            for _ in range(2):self.assertEqual(user('ui_events',body)['accepted'],1)
            user('ui_events',dict(body,events=[['button','go','home',5]]),409)
            user('ui_events',dict(body,tag='bogus'),422)
            user('ui_events',dict(body,batch='../'),422)

        def test_roles(self):
            for name in set(server.ROLES)-{'guest'}:
                client=verify.client()
                client('demo_login',dict(name=name),403)
                client('login',dict(name=name,password=server.env(name.upper()+'_PASS')))
                self.assertEqual(client('base')['role'],name)
                client('logout',{})
                self.assertEqual(client('base')['role'],'guest')

        def test_weight_query(self):
            with server.transaction() as c:
                with self.assertRaises(server.HTTPException) as result:
                    server.tune(c,'manager','manager',{})
                self.assertEqual(result.exception.status_code,409)

    class DemoIntegration(verify.Integration):
        def test_11_personal(self):
            student,care=self.users['student'],self.users['care']
            pending=[x['rid'] for x in student('help')['leave'] if x['state']=='待审批']
            self.assertEqual(len(pending),1)
            other=student('leave',dict(detail='第二张请假单',due=server.day()))['id']
            self.assertFalse(care('chat',dict(text='同意student的请假申请')).get('proposal'))
            for rid in pending+[other]:
                care('approve',dict(id=rid,status='批准',detail='已人工核对'))
            super().test_11_personal()

        @classmethod
        def setUpClass(cls):
            cls.users={r:verify.client(r) for r in server.ROLES if r!='guest'}
    skip=('test_01_', 'test_12_', 'test_14_')
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Extra)
    suite.addTests(DemoIntegration(name) for name in unittest.defaultTestLoader.getTestCaseNames(DemoIntegration) if not name.startswith(skip))
    import socket
    with socket.socket() as sock:sock.bind(('127.0.0.1',18780))
    proc=subprocess.Popen([sys.executable,'-B','-m','uvicorn','backend.server:app','--app-dir',str(ROOT),'--port','18780','--host','127.0.0.1','--no-access-log'])
    try:
        for tries in range(100):
            if proc.poll() is not None:raise RuntimeError('test server failed')
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(verify.url+'base',timeout=2) as resp:
                    if server.json.load(resp).get('demo'):break
            except OSError:time.sleep(.15)
        else:raise TimeoutError()
        from tests.integration import acceptance65
        suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(acceptance65))
        results=unittest.TextTestRunner(verbosity=2).run(suite)
        if '--edge' in sys.argv:
            from backend.activity_log import path
            first=len(path.read_text('utf8').splitlines())
            subprocess.run(['node','tests/e2e/mobile65.cjs'],check=True,env={**os.environ,'MX_DEMO_TEST':'1'})
            subprocess.run(['node','tests/e2e/browser-check.cjs'],check=True,env={**os.environ,'MX_DEMO_TEST':'1'})
            # Browser events are asynchronous. Require both the UI export action
            # and a successful server-side download by the same pseudonymous actor.
            import json
            for _ in range(60):
                activity=[json.loads(line) for line in path.read_text('utf8').splitlines()[first:] if line.endswith('}')]
                observed={x['actor'] for x in activity if x['source']=='browser' and x['name']=='csv' and x['page']=='reports'}
                completed={x['actor'] for x in activity if x['source']=='server' and x['name']=='report_download' and x['status']==200}
                if (observed & completed)-{'anonymous'}:break
                time.sleep(.05)
            else:raise AssertionError('missing browser / server report export evidence')
            assert not any(x['name']=='ui_events' and x['status']>=400 for x in activity if x['source']=='server')
            print('PASS browser export and authorized server download matched')
        if not results.wasSuccessful():raise SystemExit(1)
    finally:
        proc.terminate();proc.wait(timeout=15)

if __name__=='__main__':
    root=Path(__file__).resolve().parents[2]
    if '--run-copy' in sys.argv:
        sys.path.insert(0,str(root))
        if root.name.startswith('mx-check-') and not (root/'local').exists():run_copy()
        else:raise SystemExit('fresh directory required')
    else:
        scratch=root/'local'/'tmp'
        scratch.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch,prefix='mx-check-') as path:
            folder=Path(path)
            for directory in ('backend','demo','ops','tests','web','database'):
                shutil.copytree(root/directory,folder/directory,ignore=shutil.ignore_patterns('__pycache__'))
            args=['--edge'] if '--edge' in sys.argv else []
            result=subprocess.run([sys.executable,'-B','tests/e2e/demo_test.py','--run-copy',*args],cwd=folder)
            raise SystemExit(result.returncode)
