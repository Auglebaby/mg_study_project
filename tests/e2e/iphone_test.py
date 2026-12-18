"""Real TLS on loopback with disposable identities. Never send SMS or bind a LAN port."""
import base64, hashlib, http.client, json, os, shutil, socket, ssl, subprocess, sys, tempfile, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

root=Path(__file__).resolve().parents[2]


def run():
    import demo.__main__ as demo
    demo.configure()
    cfg=Path(os.environ['MX_CONFIG'])
    with cfg.open('a',encoding='utf8') as f:f.write('\nMX_SMS_IPHONE_SUFFIX=0000\n')
    import uvicorn
    import sqlite3
    from demo.storage.local_store import session
    with session(readonly=True) as c:
        c.execute('SELECT 1 AS n UNION ALL SELECT 2')
        assert c.fetchone()['n']==1
    try:c.fetchone()
    except sqlite3.ProgrammingError:pass
    else:raise AssertionError('cursor outlived session')
    def reader(index):
        for _ in range(80):
            with session(readonly=True) as cursor:
                cursor.execute('SELECT %s AS n UNION ALL SELECT 2',(index,))
                assert cursor.fetchone()=={'n':index}
    with ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(reader,range(8)))
    print('PASS 640 concurrent read transactions with incomplete result sets')
    from demo import iphone
    from fastapi import HTTPException
    for bad in ['localhost','127.0.0.1','0.0.0.0','224.0.0.1','::1','192.0.2.10','172.32.1.1']:
        try:iphone.private_address(bad)
        except HTTPException:continue
        raise AssertionError('invalid address allowed')
    assert iphone.private_address('192.168.2.3')=='192.168.2.3'
    # Test fixture replaces only address selection. Use a real certificate and socket.
    iphone.addresses=lambda:['127.0.0.1']
    iphone.private_address=lambda s:s
    with socket.socket() as check:
        check.bind(('127.0.0.1',0))
        iphone.PORT=check.getsockname()[1]
    import threading
    app=uvicorn.Server(uvicorn.Config('backend.server:app',host='127.0.0.1',port=0,access_log=False))
    thread=threading.Thread(target=app.run,daemon=True)
    thread.start()
    try:
        for _ in range(150):
            if app.started:break
            time.sleep(.1)
        assert app.started
        port=app.servers[0].sockets[0].getsockname()[1]
        def client(role=None):
            headers={'Content-Type':'application/json','X-MX':'1'}
            def call(op,data=None,status=200):
                conn=http.client.HTTPConnection('127.0.0.1',port,timeout=10)
                try:
                    conn.request('GET' if data is None else 'POST','/api/'+op,
                                 None if data is None else json.dumps(data),headers)
                    res=conn.getresponse()
                    if res.getheader('Set-Cookie'):headers['Cookie']=res.getheader('Set-Cookie').split(';')[0]
                    data=json.loads(res.read())
                    assert res.status==status,(op,res.status,status)
                    return data
                finally:conn.close()
            call('base')
            if role:call('login',dict(name=role,password=os.environ['MX_'+role.upper()+'_PASS']))
            return call
        admin,guest,teacher=client('admin'),client(),client('care')
        phone='13800000008'
        inputs=dict(address='127.0.0.1',peer='127.0.0.2',phone=phone,consent=True,current=os.environ['MX_ADMIN_PASS'])
        guest('shortcut_config',{},403)
        teacher('shortcut_start',{},403)
        admin('shortcut_start',dict(inputs,consent=False),422)
        admin('shortcut_start',dict(inputs,current='bad'),401)
        config=admin('shortcut_start',inputs)
        admin('shortcut_start',inputs,409)
        pair=iphone._current
        cert=base64.b64decode(config['certificate'])
        assert hashlib.sha256(cert).hexdigest()==config['fingerprint'].lower().replace(':','')
        trust=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        trust.load_verify_locations(cadata=cert)
        assert not list(Path('local/private').glob('tls-*/server.key'))
        assert 'pairing' not in admin('admin')['relay']['shortcut']
        def mobile(cmd='next',rid='',expected=200,token=None):
            con=http.client.HTTPSConnection('127.0.0.1',iphone.PORT,timeout=5,context=trust)
            try:
                headers={'X-MX-Pair':token or config['pairing'],'X-MX-Action':cmd,'X-MX-ID':rid}
                con.request('POST','/task',headers=headers)
                res=con.getresponse()
                response=json.loads(res.read())
                assert res.status==expected,(cmd,res.status,expected)
                assert res.getheader('Cache-Control')=='no-store'
                return response
            finally:con.close()
        mobile(expected=403)
        pair.peer='127.0.0.1'
        mobile(expected=403,token='invalid')
        mobile('bad',expected=422)
        guest('sms_send',dict(phone='13800000003'))
        assert mobile()['status']=='empty'
        guest('sms_send',dict(phone=phone))
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda _:mobile(),range(2)))
        assert sorted(x['status'] for x in results)==['pending','ready']
        task=next(x for x in results if x['status']=='ready')
        assert task['phone']==phone and '注册验证码' in task['body']
        rid=task['id']
        admin('sms_preview',dict(id=rid),409)
        mobile('sent','missing',409)
        mobile('cancel',rid)
        mobile('sent',rid,409)
        assert mobile()['status']=='empty'
        teacher('sms_send',dict(phone=phone,purpose='profile'))
        task=mobile()
        assert '更换手机号验证码' in task['body']
        import re
        code=re.search(r'[0-9]{6}',task['body'])[0]
        data=dict(phone=phone,code=code,version=teacher('profile')['version'])
        teacher('phone_change',data,422)
        assert mobile('sent',task['id'])['status']=='confirmed'
        mobile('sent',task['id'],409)
        assert '****' in teacher('phone_change',data)['phone']
        assert all(x['purpose']=='register' for x in admin('admin')['relay']['jobs'])
        assert phone not in json.dumps(admin('admin')['relay'])
        print('PASS HTTPS trust, IP, admin, token, target, concurrency, conflict, cancel, manual ack and binding')
        pair.end=time.monotonic()-1
        pair.thread.join(5)
        assert not pair.thread.is_alive()
        admin('shortcut_start',inputs)
        pair=iphone._current
        admin('logout',{})
        pair.thread.join(5)
        assert not pair.thread.is_alive()
        print('PASS expiry and logout shut down listener')
    finally:
        iphone.shutdown()
        app.should_exit=True
        thread.join(10)


if __name__=='__main__':
    if root.name.startswith('mx-iphone-') and not (root/'local').exists():
        run()
    else:
        (root/'local/tmp').mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root/'local/tmp',prefix='mx-iphone-') as d:
            for k in ['backend','database','ops','demo','web','tests']:
                shutil.copytree(root/k,Path(d)/k,ignore=shutil.ignore_patterns('__pycache__'))
            subprocess.run([sys.executable,'-B','-m','tests.e2e.iphone_test'],cwd=d,check=True)
