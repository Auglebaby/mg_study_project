"""Local, bounded audit stream. No request bodies, URLs or arbitrary labels."""
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
import hmac
import json
import logging
import re,sqlite3
import threading
import time
from backend.storage import ROOT, env, require

PAGES=frozenset('home catalog offers applications security cohort evaluation ops wechat inbox chat assess leads daily team study help orders events reports admin logs'.split())
ACTIONS=frozenset(('shortcut_config shortcut_start shortcut_stop shortcut_confirm shortcut_guide profile profile_save avatar_save avatar_remove phone_change password_change access_request access_review access_revoke account activity advance analysis apply_download apply_progress apply_revoke apply_share apply_start apply_upload approve book cancel case_add case_run channel_spend chat checkin_preview checkin_toggle claim close complaint contact daily deadline register account_review custom_reminder sms_send sms_preview sms_confirm sms_cancel destination_draft edit fee finish follow forget grade intake kb knowledge_import knowledge_search leadedit leave login logout material_pack message mfa_begin mfa_confirm mood offer_create offer_review order parse_note policy_refresh progress prospect publish publishfee rate recheck refresh_cohort reminder remove reply report report_download report_open retry_event schedule_run send set_duty speak submit subscribe sync task unsubscribe verifyfee voice weights withdraw').split())
CONTROLS=ACTIONS | frozenset('profile-avatar avatar-pick avatar-save avatar-remove profile-edit profile-password profile-phone admin-tab notice-open task-open sms-code list-page list-load locate paste-text jump-latest event-page offer-filter offer-page assign reject register batch-page batch-reset choose-country country crm-page crm-tab csv decline go intervene lead-country match_offer menu mic notice open-draft order-project parse-note personal print proposal pull quick refresh sample_mode taskdone template today week button link select checkbox file radio details form'.split())
EVENTS={'page':PAGES,'button':CONTROLS,'form':CONTROLS,'change':CONTROLS,'failure':frozenset(['render','invalid','network','script','operation'])}
EVENTS['export']=frozenset(['csv','print','apply_download','report_download'])
path=ROOT/'local'/'audit'/'activity.jsonl'
thread=None
sink=None
errors=0
db=None
lock=threading.Lock()
wake=threading.Event()
closing=threading.Event()
next_cleanup=0

def alias(value):
    if not value:return 'anonymous'
    return hmac.digest(env('SIGN').encode(),('audit:'+str(value)).encode(),'sha256').hex()[:24]

def ticket(actor):
    # A write-only browser attribution tag. It is never an authorization credential.
    key=alias(actor)
    return key+'.'+alias('client:'+key)

class Writer(RotatingFileHandler):
    def handleError(self,record):
        raise OSError('log mirror unavailable')

def alarm():
    global errors
    errors+=1
    if errors==1:print('audit: storage degraded',flush=True)

def consume():
    while True:
        wake.wait(2)
        wake.clear()
        if not closing.is_set():closing.wait(.04)  # Batch only the JSONL mirror, never the durable commit.
        try:
            while True:
                with lock:
                    rows=db.execute("SELECT seq,body FROM events WHERE mirrored=0 ORDER BY seq LIMIT 128").fetchall()
                if not rows:break
                for seq,body in rows:
                    sink.handle(logging.LogRecord('activity',logging.INFO,'',0,body,(),None))
                with lock,db:
                    db.execute('UPDATE events SET mirrored=1 WHERE mirrored=0 AND seq<=?',(seq,))
        except (OSError,sqlite3.Error):
            alarm()
            if not closing.is_set():closing.wait(1)
        if closing.is_set():return

def start():
    global thread,sink,db
    path.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(path.with_name('events.sqlite3'),timeout=4,check_same_thread=False)
    db.executescript("""
        PRAGMA journal_mode=WAL;
        PRAGMA synchronous=FULL;
        CREATE TABLE IF NOT EXISTS events(
            seq INTEGER PRIMARY KEY, stamp INTEGER NOT NULL, body TEXT NOT NULL,
            mirrored INTEGER NOT NULL DEFAULT 0);
        CREATE INDEX IF NOT EXISTS pending ON events(seq) WHERE mirrored=0;
        CREATE INDEX IF NOT EXISTS retention ON events(stamp);
        CREATE TABLE IF NOT EXISTS receipts(
            id TEXT PRIMARY KEY, checksum TEXT NOT NULL, stamp INTEGER NOT NULL);
        CREATE INDEX IF NOT EXISTS expires ON receipts(stamp);
    """)
    sink=Writer(path,maxBytes=16777216,backupCount=7,encoding='utf-8',delay=True)
    closing.clear()
    wake.set()
    thread=threading.Thread(target=consume,daemon=True,name='audit')
    thread.start()

def stop():
    closing.set()
    wake.set()
    thread.join()
    sink.close()
    db.close()

def persist(rows,batch='',checksum=''):
    global next_cleanup
    now=int(time.time())
    with lock,db:
        if batch:
            inserted=db.execute('INSERT OR IGNORE INTO receipts VALUES(?,?,?)',(batch,checksum,now))
            if not inserted.rowcount:
                match=db.execute('SELECT checksum FROM receipts WHERE id=?',(batch,)).fetchone()
                require(match and match[0]==checksum,'批次内容已变更',409)
                return
        db.executemany('INSERT INTO events(stamp,body) VALUES(?,?)',[(now,row) for row in rows])
        if now>=next_cleanup:
            cutoff=now-30*86400
            db.execute('DELETE FROM events WHERE mirrored=1 AND stamp<?',(cutoff,))
            db.execute('DELETE FROM receipts WHERE stamp<?',(cutoff,))
            next_cleanup=now+3600
    wake.set()

def record(actor,source,kind,name,ms,status,page='',client_at=None):
    data=dict(at=datetime.now(timezone.utc).isoformat(timespec='milliseconds'),
              actor=actor,source=source,kind=kind,name=name,
              ms=round(ms,2),status=status,page=page)
    if client_at is not None:data['client_ms']=client_at
    return json.dumps(data,separators=(',',':'))

def client(actor,body):
    events=body.get('events')
    require(set(body) in ({'events'},{'events','batch','tag'}) and type(events) is list and 1<=len(events)<=24,'事件数量无效')
    key=alias(actor)
    batch=checksum=''
    if 'tag' in body:
        tag=body['tag']
        require(isinstance(tag,str) and re.fullmatch(r'[a-f0-9]{24}\.[a-f0-9]{24}',tag) and
                hmac.compare_digest(tag[25:],alias('client:'+tag[:24])),'无效事件标签',422)
        key=tag[:24]
        bid=body['batch']
        require(isinstance(bid,str) and re.fullmatch('[a-f0-9]{32}',bid),'无效批次')
        batch=alias('batch:'+key+':'+bid)
    checked=[]
    for event in events:
        require(type(event) is list and len(event) in (4,5),'事件格式无效')
        kind,name,page,ms=event[:4]
        client_at=event[4] if len(event)==5 else None
        require(client_at is None or (type(client_at) is int and 946684800000<=client_at<4102444800000),'时间格式无效')
        require(all(type(v) is str for v in (kind,name,page)) and kind in EVENTS and
                (name in EVENTS[kind] or name=='other') and (page in PAGES or page=='') and
                type(ms) is int and 0<=ms<=3600000,'事件标识无效')
        checked.append(record(key,'browser',kind,name,ms,'failed' if kind=='failure' else 'observed',page,client_at))
    if batch:checksum=alias(json.dumps(events))
    try:persist(checked,batch,checksum)
    except (sqlite3.Error,OSError):
        alarm()
        require(False,'日志存储暂不可用，请重试',503)
    return {'accepted':len(checked)}

def http(request,started,status):
    path=request.url.path
    if status<400 and (path=='/api/ui_events' or path.startswith('/assets/')):return
    key=path[5:] if path.startswith('/api/') else ''
    name='index' if path=='/' else key if key in ACTIONS|PAGES|{'base','ui_events'} else 'other'
    kind=('page' if path=='/' else 'export' if name in ('report_download','apply_download')
          else 'query' if request.method=='GET' or name=='knowledge_search' else 'action')
    body=record(alias(getattr(request.state,'actor','')),'server',kind,name,(time.perf_counter()-started)*1000,status)
    try:persist([body])
    except (sqlite3.Error,OSError):
        alarm()
        try:sink.handle(logging.LogRecord('activity',logging.INFO,'',0,body,(),None))
        except OSError:alarm()


def recent():
    with lock:
        rows=db.execute('SELECT body FROM events ORDER BY seq DESC LIMIT 30').fetchall()
    return [json.loads(row[0]) for row in rows]
