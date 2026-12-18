"""Compare a trusted pre-restructure checkout to this tree, in disposable copies."""
from datetime import datetime,timedelta,timezone
import http.client
import json
import math
from pathlib import Path
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack,contextmanager

ROOT=Path(__file__).resolve().parents[2]
CASES=['/','/assets/hero.png','/api/base','/api/offers','/api/assess?page=1',
       '/api/leads?part=leads&page=3','/api/leads?part=follow&page=2',
       '/api/reports?brief=true','/api/cohort?batch=sample','/api/intake','/api/report','/api/chat']
DAY=datetime.now(timezone(timedelta(hours=8))).date().isoformat()
POST={'/api/report':dict(start=DAY,end=DAY),'/api/chat':dict(text='你好'),
      '/api/intake':dict(text='19岁 高中毕业 德语A2',consent=True)}

@contextmanager
def launch(tree,folder):
    new=(tree/'demo/__main__.py').exists()
    for item in ('backend','database','ops','web','demo'):
        if (tree/item).exists():
            shutil.copytree(tree/item,folder/item,ignore=shutil.ignore_patterns('__pycache__','demo_material.json'))
    if not new:
        samples=json.loads((ROOT/'demo/fixtures/knowledge.json').read_bytes())
        (folder/'database/demo_material.json').write_text(json.dumps([x for x in samples if not x['source'].endswith('问答')]),'utf8')
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port=s.getsockname()[1]
    module='import demo.__main__ as demo' if new else 'from backend import demo'
    code=module+f";demo.configure();import uvicorn;uvicorn.run('backend.server:app',host='127.0.0.1',port={port},access_log=False)"
    p=subprocess.Popen([sys.executable,'-B','-c',code],cwd=folder)
    connection=http.client.HTTPConnection('127.0.0.1',port,timeout=15)
    headers={'X-MX':'1','Content-Type':'application/json'}
    def hit(path,body=None):
        start=time.perf_counter_ns()
        connection.request('POST' if body else 'GET',path,json.dumps(body) if body else None,headers)
        response=connection.getresponse()
        data=response.read()
        elapsed=(time.perf_counter_ns()-start)/1e6
        if response.status!=200:raise RuntimeError((response.status,path))
        if cookie:=response.getheader('Set-Cookie'):headers['Cookie']=cookie.split(';')[0]
        if path.startswith('/api/'):
            result=json.loads(data)
            if path=='/api/base' and not result['demo']:raise RuntimeError('demo only')
            if path=='/api/intake':assert len(result['items'])==1
            if path=='/api/chat':assert result['answer']
            if path=='/api/report':assert result['sections']
            result.pop('auditTag',None)
            shape={key:len(value) if isinstance(value,list) else type(value).__name__ for key,value in result.items()}
            if 'part=' in path and shape[path.split('part=')[1].split('&')[0]]!=50:raise ValueError(shape)
        else:shape=len(data) if path!='/' else b'<html' in data
        return elapsed,shape
    try:
        for _ in range(200):
            if p.poll() is not None:raise RuntimeError('startup failed')
            try:
                hit('/api/base')
                break
            except OSError:connection.close();time.sleep(.15)
        else:raise TimeoutError()
        connection.close()
        config=(folder/'local/demo/settings.env').read_text('utf8').splitlines()
        password=next(v.split('=',1)[1] for v in config if v.startswith('MX_MANAGER_PASS='))
        def authorized(path,body=None):
            if path=='/api/login':body=dict(name='manager',password=password)
            return hit(path,body)
        yield authorized
    finally:
        connection.close()
        p.terminate()
        p.wait(timeout=10)
        if sys.platform=="win32":time.sleep(.45)

def compare(old):
    with tempfile.TemporaryDirectory() as scratch,ExitStack() as stack:
        pair=[stack.enter_context(launch(tree,Path(scratch)/str(i))) for i,tree in enumerate((old,ROOT))]
        for client in pair:client('/api/login')
        output={}
        for path in CASES:
            print('Timing',path,file=sys.stderr,flush=True)
            values=[[],[]]
            for iteration in range(35):
                if path in POST and iteration%10==0:
                    for client in pair:client('/api/login')
                shape=[]
                for index in ([0,1] if iteration%2==0 else [1,0]):
                    elapsed,summary=pair[index](path,POST.get(path))
                    shape.append(summary)
                    if iteration>=5:values[index].append(elapsed)
                if shape[0]!=shape[1]:raise ValueError((path,shape))
            output[path]=[dict(median=round(statistics.median(v),4),p95=round(sorted(v)[math.ceil(.95*len(v))-1],4)) for v in values]
        print(json.dumps(output,indent=2))

if __name__=='__main__':
    compare(Path(sys.argv[1]).resolve())
