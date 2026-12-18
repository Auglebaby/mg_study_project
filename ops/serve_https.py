"""HTTPS origin server. No default public bind. Never enables quick identity switching."""
from backend.storage import env,LOCAL_DEMO
from backend.release_gate import check,require_ready
from urllib.parse import urlsplit
import sys,uvicorn
if __name__=='__main__':
    if '--check' in sys.argv:
        problems=check(env,demo=LOCAL_DEMO,production=True)
        if problems:
            print('BLOCKED · '+', '.join(problems))
            raise SystemExit(2)
        print('配置检查通过，仍须完成真实环境验收。')
        raise SystemExit()
    require_ready(env,LOCAL_DEMO)
    origin=urlsplit(env('PUBLIC_ORIGIN'))
    uvicorn.run('backend.server:app',host='0.0.0.0' if env('CONTAINER')=='1' else '127.0.0.1',port=8443 if env('CONTAINER')=='1' else origin.port or 443,proxy_headers=False,
                ssl_keyfile=env('TLS_KEY'),ssl_certfile=env('TLS_CERT'),server_header=False,
                limit_concurrency=96,timeout_keep_alive=5,access_log=False)
