"""Reuse connections only to the process-local demo LLM gateway."""
import http.client
import json
import threading
import time

_state=threading.local()
LIMIT=4*1024*1024

def disconnect():
    conn=getattr(_state,'connection',None)
    if conn is not None:
        _state.connection=None
        conn.close()

def post(port,path,data,token,timeout):
    key=(port,timeout)
    if (getattr(_state,'key',None)!=key or
            time.monotonic()-getattr(_state,'last',0)>15):
        disconnect()
    conn=getattr(_state,'connection',None)
    if conn is None:
        conn=http.client.HTTPConnection('127.0.0.1',port,timeout=timeout)
        _state.key=key
        _state.connection=conn
    headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'}
    try:
        conn.request('POST',path,body=data,headers=headers)
        with conn.getresponse() as response:
            if response.status!=200:raise OSError('Gateway unavailable')
            raw=response.read(LIMIT+1)
            if len(raw)>LIMIT:raise ValueError('Gateway payload too large')
            result=json.loads(raw)
        _state.last=time.monotonic()
        return result
    except Exception:
        disconnect()
        raise
