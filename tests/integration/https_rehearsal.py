"""Local-only acceptance rehearsal. Needs a disposable QA compose instance and local TLS certificate."""
import concurrent.futures as futures
import http.cookiejar,json,os,secrets,ssl,statistics,subprocess,sys,time,urllib.error,urllib.request
from pathlib import Path
from backend.storage import env,transaction,cfg
from tests.performance.benchmark import require_trial

def run():
    require_trial()
    assert not os.getenv('MX_WORLD_QA') and cfg.name=='.env.trial'
    from ops import launch
    launch.ready()
    root=cfg.parent
    origin='https://127.0.0.1:18785'
    crt=str(root/'qa.crt')
    context=ssl.create_default_context(cafile=crt)
    profile=dict(os.environ,MX_ENV='preproduction',MX_PUBLIC_ORIGIN=origin,MX_HTTPS='1',MX_TLS_CERT=crt,MX_TLS_KEY=str(root/'qa.key'))
    proc=subprocess.Popen([sys.executable,'-B','-m','ops.serve_https'],env=profile)
    def browser():
        jar=http.cookiejar.CookieJar()
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(jar),urllib.request.HTTPSHandler(context=context))
        def call(path,body=None,status=200,site=origin):
            h={'Origin':site,'X-MX':'1','Content-Type':'application/json'}
            req=urllib.request.Request(origin+'/api/'+path,None if body is None else json.dumps(body).encode(),headers=h)
            try:resp=opener.open(req,timeout=20)
            except urllib.error.HTTPError as e:resp=e
            with resp:
                if resp.status!=status:raise AssertionError((path,resp.status,status))
                if status==200:
                    assert resp.headers.get('Strict-Transport-Security')
                    assert resp.headers.get('Cache-Control')=='no-store'
                    if resp.headers.get('Set-Cookie'):
                        assert all(k in resp.headers['Set-Cookie'] for k in ['__Host-mx','HttpOnly','SameSite=strict','Secure','Path=/'])
                return json.load(resp)
        return call
    try:
        g=browser()
        for n in range(240):
            if proc.poll()!=None:raise RuntimeError('HTTPS unavailable')
            try:
                info=g('base')
                if info['httpsMode'] and not info['demo']:break
            except OSError:time.sleep(.4)
        else:raise TimeoutError()
        assert info['role']=='guest' and info['countries']==['德国','新加坡']
        g('admin',status=403)
        g('demo_login',dict(name='staff'),403)
        g('chat',dict(text='你好'),403,site='https://other.invalid')
        assert g('chat',dict(text='你好'))['answer']
        assert '未审核' in g('chat',dict(text='法国留学'))['answer'] or '没有已审核' in g('chat',dict(text='法国留学'))['answer']
        print('PASS TLS, secure cookie, origin, anonymous FAQ, role gate and simulated login isolation')
        admin=browser()
        admin('base')
        from backend.identity import otp
        admin('login',dict(name='admin',password=env('ADMIN_PASS')),401)
        code=otp(env('ADMIN_TOTP'),int(time.time())//30)
        admin('login',dict(name='admin',password=env('ADMIN_PASS'),otp=code))
        g('login',dict(name='admin',password=env('ADMIN_PASS'),otp=code),401)
        print('PASS administrator MFA and replay rejection')
        admin('material_pack',{},403)
        entry=admin('destination_draft',dict(country='英国',majors='工程设计,数学',backgrounds='高中毕业',detail='仅供预生产流程验证',source='内部测试',until='2099-01-01'))
        assert '英国' not in g('base')['countries']
        admin('publish',entry)
        assert '英国' in g('base')['countries']
        result=g('intake',dict(destination='英国',text='高中毕业 数学',consent=True))['items'][0]['plans'][0]
        assert result['special']=='数学' and result['publication']==entry['id']
        assert '工程设计' in g('chat',dict(text='英国留学'))['answer']
        admin('publish',entry)
        assert '英国' not in g('base')['countries']
        g('intake',dict(destination='英国',text='高中毕业',consent=True),422)
        print('PASS approved destination workflow, public visibility, withdrawal, assessment and chat')
        def create(role,teacher=''):
            name=role+secrets.token_hex(5)
            password=secrets.token_urlsafe(22)
            admin('account',dict(name=name,password=password,role=role,title='体验'+name,team='测试',special='测试',teacher=teacher))
            user=browser()
            user('base')
            user('login',dict(name=name,password=password))
            assert user('base')['role']==role
            return name,user
        first,care=create('care')
        other,second=create('care')
        student,s=create('student',first)
        worker,staff=create('staff')
        staff('reports',status=403)
        staff('report_download',dict(id='1'*24),403)
        s('intake',dict(text='高中毕业 德语A2 19岁',consent=True))
        manager,head=create('manager')
        req=admin('access_request',dict(target=worker,kind='调岗',scopeValue='运营部',detail='调岗演练'))
        head('access_review',dict(id=req['id'],status='批准'))
        staff('report_download',dict(id='1'*24),401)
        staff('reports',status=403)
        print('PASS reassignment invalidated old session before export and report view')
        grade=care('grade',dict(title='数学',detail='86分',student=student))
        assert any(x['rid']==grade['id'] for x in s('study')['grades'])
        assert all(x['rid']!=grade['id'] for x in second('study')['grades'])
        assert '86分' not in second('chat',dict(text='查一下'+student+'的数学成绩'))['answer']
        second('grade',dict(title='数学',detail='90分',student=student),403)
        second('edit',dict(kind='grade',id=grade['id'],detail='90分'),403)
        second('sync',dict(source='SIS',student=student),403)
        ticket=s('complaint',dict(detail='申请反馈'))['id']
        second('reply',dict(id=ticket,detail='处理',status='处理中'),403)
        care('reply',dict(id=ticket,detail='处理',status='待评价'))
        assert any('投诉已解决' in x['title'] for x in s('base')['notices'])
        s('logout',{})
        s('study',status=403)
        print('PASS password login, logout, staff/learner and two assigned teachers, feedback and academic access')
        def job(i):
            api=browser()
            started=time.perf_counter()
            assert api('base')['role']=='guest'
            assert api('chat',dict(text='你好'))['answer']
            return (time.perf_counter()-started)*1000
        with futures.ThreadPoolExecutor(12) as pool:ms=sorted(pool.map(job,range(60)))
        print('PASS 12 workers / 60 guest sessions / 120 HTTPS requests / base+chat p50 %.1f ms, p95 %.1f ms, max %.1f ms'%(statistics.median(ms),ms[56],ms[-1]))
        for i in range(15):g('speak',dict(text='模拟'),503)
        g('speak',dict(text='模拟'),429)
        print('PASS missing media service has explicit error, per-session throttle')
    finally:
        proc.terminate()
        proc.wait(20)
if __name__=='__main__':run()
