import os,subprocess,sys,socket,time,json,shutil,urllib.request,tempfile
from pathlib import Path
base=Path(__file__).resolve().parents[2]
(base/'local/tmp').mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(dir=base/'local/tmp',prefix='auth-check-') as folder:
    folder=Path(folder)
    for name in ['backend','database','ops','demo','web','tests']:
        shutil.copytree(base/name,folder/name,ignore=shutil.ignore_patterns('__pycache__'))
    with socket.socket() as sock:sock.bind(('127.0.0.1',18783))
    code="import demo.__main__ as d; d.configure();import uvicorn;uvicorn.run('backend.server:app',host='127.0.0.1',port=18783,access_log=False)"
    p=subprocess.Popen([sys.executable,'-B','-c',code],cwd=folder)
    try:
        for _ in range(180):
            if p.poll()!=None:raise RuntimeError('Server failed')
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://127.0.0.1:18783/api/base',timeout=5) as r:
                    if json.load(r)['demo']:break
            except OSError:time.sleep(.3)
        else:raise TimeoutError()
        env={**os.environ,'MX_CONFIG':str(folder/'local/demo/settings.env'),'MX_DEMO_TEST':'1'}
        subprocess.run(['node','tests/e2e/profile.cjs'],cwd=folder,env=env,check=True)
    finally:
        p.terminate();p.wait(timeout=20);time.sleep(1)
