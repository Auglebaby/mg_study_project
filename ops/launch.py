"""Start only on the loopback interface."""
import time,webbrowser,threading,urllib.request
import uvicorn
from backend import storage
def ready():
    for n in range(240):
        try:
            con=storage.connect();con.close()
            storage.cache.ping()
            storage.blobs.bucket_exists(storage.bucket)
            storage.vector('schema')
            return
        except Exception as e:
            if n%10==0:print('正在等待私有基础服务启动',type(e).__name__,flush=True)
            time.sleep(2)
    raise SystemExit('基础服务未就绪。请检查 Docker Desktop 及数据库卷对应的环境文件。')
def open_page(port=18779):
    url=f'http://127.0.0.1:{port}'
    for _ in range(7200):
        time.sleep(1)
        try:
            with urllib.request.urlopen(url,timeout=2) as r:
                if r.status==200 and '镁学服务' in r.read().decode('utf8'):
                    webbrowser.open(url);return
        except OSError:pass
if __name__=='__main__':
    if storage.env('ENV')!='private':raise SystemExit('HTTPS 环境请使用 serve_https.py')
    ready()
    port=18783 if storage.env('DB_PORT')=='23961' else 18779
    print('准备建表，首次运行请保留此窗口。完成后自动打开浏览器。',flush=True)
    if storage.env('NO_BROWSER')!='1':
        threading.Thread(target=open_page,args=(port,),daemon=True).start()
    uvicorn.run('backend.server:app',host='127.0.0.1',port=port,access_log=False)
