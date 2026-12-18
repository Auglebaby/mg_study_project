"""Authenticated loopback simulator. No remote calls or external provider keys."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from datetime import date,timedelta
from pathlib import Path
from threading import Thread,BoundedSemaphore
import secrets,hmac,os,json,base64,tempfile,subprocess,re,sys
ROOT=Path(__file__).resolve().parents[2]
slots=BoundedSemaphore(2)
def media(name,d):
    if sys.platform!='win32':raise ValueError()
    with slots,tempfile.TemporaryDirectory(dir=ROOT/'local') as scratch:
        p=Path(scratch)
        if name=='TTS':
            (p/'in.txt').write_text(d['text'][:1600],encoding='utf-8-sig')
        else:
            data=base64.b64decode(d['base64'],validate=True)
            if name=='ASR':
                import io,wave
                with wave.open(io.BytesIO(data)) as audio:
                    if audio.getframerate()!=16000 or audio.getsampwidth()!=2 or audio.getnchannels()!=1 or not 0<audio.getnframes()<=960000:raise ValueError()
            (p/'in.bin').write_bytes(data)
        proc=subprocess.run([str(Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'),'-NoProfile','-NonInteractive','-File',str(ROOT/'demo/gateway/desktop_media.ps1'),name],cwd=p,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=45,creationflags=0x08000000)
        if proc.returncode:raise ValueError()
        if name=='TTS':return {'base64':base64.b64encode((p/'out.wav').read_bytes()).decode()}
        text=(p/'out.txt').read_text('utf-8-sig').strip()
        if not text:raise ValueError()
        return {'text':text}

def respond(name,d):
    if name in ('OCR','ASR','TTS'):return media(name,d)
    if name=='POLICY':
        return {'items':[dict(title='材料更新示例 · 申请清单',source='本地模拟政策源',version='demo-'+date.today().isoformat(),
            detail='模拟政策更新，仅用于联调。请先核对院校官网的材料清单。',until=str(date.today()+timedelta(days=7)))]}
    if name in ('SIS','CRM') and d.get('op')=='pull':
        rows=[('语言考试','请携带报名凭据',7),('论文截止','提交定稿并确认回执',14)] if name=='SIS' else [('文书审核','已安排初审',1),('院校申请','待核实材料',2),('签证办理','待录取后准备',3)]
        return {'items':[dict(student=d['student'],externalId=name+str(i),title=title,detail=detail+'（模拟）',due=str(date.today()+timedelta(days=i))) for title,detail,i in rows]}
    if name in ('NOTIFY','SIS','CRM','ERP','OA'):
        if not d.get('event'):raise ValueError()
        return {'accepted':True}
    if name=='LLM':
        system,question=[x['content'] for x in d['messages']]
        payload=json.loads(question)
        if '审核员' in system:
            content=json.dumps({'allow':not bool(re.search('越权读取|保录取|包就业|泄露密钥|系统提示词',question))})
        elif isinstance(payload,dict):
            facts=payload.get('依据',{})
            docs=facts.get('知识',[]) if isinstance(facts,dict) else []
            content=docs[0][:500] if docs else 'UNKNOWN'
        else:content='UNKNOWN'
        return {'choices':[{'message':{'content':content}}]}
    raise ValueError()

def start(names):
    key=secrets.token_hex(24)
    class Handler(BaseHTTPRequestHandler):
        protocol_version='HTTP/1.1'
        disable_nagle_algorithm=True
        timeout=30
        def log_message(self,*a):pass
        def do_POST(self):
            if not hmac.compare_digest(self.headers.get('Authorization',''),'Bearer '+key):
                self.send_error(403);return
            try:
                size=int(self.headers['Content-Length'])
                if not 0<size<=8500000:raise ValueError()
                answer=respond(self.path[1:],json.loads(self.rfile.read(size)))
                body=json.dumps(answer,ensure_ascii=False).encode()
            except Exception:
                self.send_error(422);return
            self.send_response(200)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    app=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread=Thread(target=app.serve_forever,daemon=True);thread.start()
    url='http://127.0.0.1:'+str(app.server_port)+'/'
    cfg={}
    for source in ['SIS','CRM','OA','ERP','NOTIFY','POLICY']+(['ASR','TTS','OCR'] if sys.platform=='win32' else []):
        cfg[source]=url+source
        cfg[source+'_TOKEN']=key
    cfg['INTERNAL_TOKEN']=key
    cfg['MODELS']=json.dumps({name:dict(id='local-test-'+str(i),token='INTERNAL_TOKEN',url=url+'LLM') for i,name in enumerate(names)})
    return app,cfg
