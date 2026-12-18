"""Private single-organisation runtime. No access to a host database."""
import os, json, secrets, io, hashlib, re, math, uuid, urllib.request, urllib.error, datetime as dt
from pathlib import Path
from contextlib import contextmanager
from urllib.parse import urlsplit
import pymysql, redis
from minio import Minio
from fastapi import HTTPException

ROOT=Path(__file__).resolve().parents[1]
cfg=Path(os.getenv('MX_CONFIG',ROOT/'.env'))
if cfg.is_file():
    for line in cfg.read_text(encoding='utf-8-sig').splitlines():
        if '=' in line and line.startswith('MX_'):
            k,v=line.split('=',1)
            os.environ.setdefault(k,v.strip())
LOCAL_DEMO=os.getenv('MX_RUNTIME')=='local-demo' and cfg.resolve()==ROOT/'local'/'demo'/'settings.env'
LOCAL_ENDPOINTS={}
def env(key,default=''):
    if LOCAL_DEMO and (key in ('MODELS','EMBED','OCR','ASR','TTS','CRM','ERP','OA','NOTIFY','SIS','POLICY','INTERNAL_TOKEN') or key.endswith('_TOKEN')):
        return LOCAL_ENDPOINTS.get(key,'')
    return os.getenv('MX_'+key,default)
CONTAINER=env('CONTAINER')=='1'
def require(condition,msg,code=422):
    if not condition: raise HTTPException(code,msg)
def now(): return dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).replace(tzinfo=None)
def day(offset=0): return (now().date()+dt.timedelta(days=offset)).isoformat()
def uid(): return secrets.token_hex(12)
def digest(x): return hashlib.sha256(x.encode() if isinstance(x,str) else x).hexdigest()
def js(x): return json.dumps(x,ensure_ascii=False,default=str,separators=(',',':'))
def mask(t):
    t=re.sub(r'[\w.+-]+@[\w.-]+\.\w+','〔邮箱〕',str(t))
    t=re.sub(r'(?<!\d)\d{7,19}[Xx]?(?!\d)',lambda m:m[0][:3]+'****'+m[0][-3:],t)
    return re.sub(r'(身份证|住址|密码|银行卡|家庭地址)[：:\s]*[^，。；\s]+',r'\1〔隐藏〕',t)
def field(d,k,maxlen=300):
    raw=d.get(k)
    require(isinstance(raw,(str,int,float)) and not isinstance(raw,bool) and (isinstance(raw,str) or k in ('cap','star','amount')),'字段类型错误 · '+k)
    s=str(raw).strip()
    require(0<len(s)<=maxlen,'请核对必填字段和长度 · '+k)
    return s
def firm_uid(s):
    import hmac
    return hmac.new(env('SIGN').encode(),s.encode(),hashlib.sha256).hexdigest()

tables=tuple(('''sys_role sys_user sys_organization profile_rule customer_source customer_profile crm_lead crm_follow_up knowledge_base chat_session chat_message course_project event_lecture event_registration student_info student_score student_admin_service student_psych_profile student_psych_record student_psych_alert student_feedback_ticket application_progress employee_daily_report onboarding_guide todo_item report_generation report_schedule intent_config overseas_life_knowledge academic_deadline notification_log customer_identity org_membership access_grant access_audit service_event profile_assessment answer_evidence consult_case student_application academic_reminder client_organization client_contact service_order order_participant fee_standard_item order_fee_item fee_verification delivery_milestone acceptance_record class_group class_enrollment lesson_session attendance_record completion_record study_trip trip_stop contest_entry contest_member contest_review training_room trip_checkin delivery_asset prospect_profile formal_customer_profile prospect_assignment contact_permission agent_route_version agent_review_event conversion_weight_version sales_attribution faq_version intake_batch intake_item handoff_case''').split())
# Numbering follows V5 T01–T63, then T64–T75.
def tbl(i):
    assert type(i) is int and 1<=i<=len(tables)
    return '`'+tables[i-1]+'`'
def ddl(i):
    extra=',KEY ix_created(created)' if i in (7,8,19,21,23) else ''
    if i in (7,8,64,65):extra+=',KEY ix_page(owner,created,rid),KEY ix_recent(created,rid)'
    return f"""CREATE TABLE IF NOT EXISTS {tbl(i)} (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created){extra}
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin"""
def connect():
    if LOCAL_DEMO:raise RuntimeError('演示模式不连接 MySQL')
    return pymysql.connect(host='database' if CONTAINER else '127.0.0.1',port=int(env("DB_PORT","23961")),user='mxsvc',password=env('DB_KEY'),database='mxedu',charset='utf8mb4',connect_timeout=4,read_timeout=300,write_timeout=10,cursorclass=pymysql.cursors.DictCursor)
# Pool only connections which have committed successfully. Never retry a write.
import queue,time
_pool=queue.LifoQueue(maxsize=12)
def checkout():
    while True:
        try:stamp,con=_pool.get_nowait()
        except queue.Empty:return connect()
        age=time.monotonic()-stamp
        if age<45 and con.open:
            try:
                if age>5:con.ping(reconnect=False)
                return con
            except pymysql.MySQLError:pass
        if con.open:con.close()
def release(con):
    try:_pool.put_nowait((time.monotonic(),con))
    except queue.Full:con.close()
def drain_pool():
    while True:
        try:_,con=_pool.get_nowait()
        except queue.Empty:break
        if con.open:con.close()
@contextmanager
def transaction(readonly=False):
    if LOCAL_DEMO:
        try:
            with local_store.session(readonly=readonly) as cursor:
                yield cursor
        except local_store.sqlite3.IntegrityError as exc:
            raise HTTPException(409,'记录已存在或格式不符，请刷新后重试') from exc
        return
    con=checkout()
    try:
        with con.cursor() as c: yield c
        con.commit()
    except pymysql.IntegrityError as e:
        con.rollback()
        raise HTTPException(409,'该记录已存在，请刷新核对，勿重复提交') from e
    except Exception:
        if con.open:con.rollback()
        raise
    else:
        release(con)
        con=None
    finally:
        if con is not None and con.open:con.close()
def record(r):
    if not r:return None
    d=json.loads(r.pop('data'))
    r.pop('refkey',None)
    return {**d,**r}
def fetch(c,i,rid=None,ref=None,lock=False):
    key='rid' if rid else 'refkey'
    c.execute(f"SELECT * FROM {tbl(i)} WHERE {key}=%s"+(' FOR UPDATE' if lock else ''),(rid or ref,))
    return record(c.fetchone())
def rows(c,i,owner=None,state=None,limit=250):
    where=['1=1'];args=[]
    for k,v in [('owner',owner),('state',state)]:
        if v is not None: where.append(k+'=%s');args.append(v)
    c.execute(f"SELECT * FROM {tbl(i)} WHERE "+' AND '.join(where)+' ORDER BY created DESC'+(' LIMIT '+str(int(limit)) if limit else ''),args)
    return [record(x) for x in c.fetchall()]
def put(c,i,owner,state,d,ref=None):
    rid=uid();t=now()
    c.execute(f'INSERT INTO {tbl(i)} (rid,owner,state,data,refkey,created,updated) VALUES (%s,%s,%s,%s,%s,%s,%s)',(rid,owner,state,js(d),ref,t,t))
    return rid
def insert_many(c,i,entries):
    if not entries:return
    sql=f'INSERT INTO {tbl(i)} (rid,owner,state,data,created,updated) VALUES (%s,%s,%s,%s,%s,%s)'
    c.executemany(sql,entries)
def range_rows(c,i,start,end,states=None):
    sql=f'SELECT * FROM {tbl(i)} WHERE created >= %s AND created < %s'
    params=[start,dt.date.fromisoformat(end)+dt.timedelta(days=1)]
    if states:
        sql+=' AND state IN ('+','.join(['%s']*len(states))+')'
        params.extend(states)
    c.execute(sql+' ORDER BY created DESC',params)
    return [record(x) for x in c.fetchall()]
def change(c,i,r,state=None,d=None,owner=None):
    data={k:v for k,v in r.items() if k not in ['rid','owner','revision','created','updated','state']}
    if d:data.update(d)
    c.execute(f'UPDATE {tbl(i)} SET data=%s,state=%s,owner=%s,revision=revision+1,updated=%s WHERE rid=%s AND revision=%s',(js(data),state or r['state'],owner or r['owner'],now(),r['rid'],r['revision']))
    require(c.rowcount==1,'数据已变更，请刷新后重试',409)
def audit(c,user,what,target,phase='成功'):
    from backend.activity_log import alias
    return put(c,35,alias(user),phase,{'action':what,'target':alias(target)})
def notify(c,to,text,topic):
    return put(c,31,to,'未读',{'title':mask(text),'topic':topic})
cache=redis.Redis(host='sessions' if CONTAINER else '127.0.0.1',port=6379 if CONTAINER else 23962,password=env('CACHE_KEY'),decode_responses=True,socket_timeout=3)
blobs=None if not env('STORE_KEY') else Minio('objects:9000' if CONTAINER else '127.0.0.1:23964',access_key='mxobjects',secret_key=env('STORE_KEY'),secure=False)
bucket='mx-private'
if LOCAL_DEMO:
    from demo.storage import local_store
    from demo.storage.local_cache import LocalCache
    cache=LocalCache()
    blobs=local_store.FileStore()
def slow(key):
    n=cache.incr(key)
    if n==1:cache.expire(key,60)
    require(n<=15,'尝试频繁，请稍后再试',429)

def savefile(key,content):
    blobs.put_object(bucket,key,io.BytesIO(content),len(content),content_type='application/octet-stream')
def getfile(key):
    if LOCAL_DEMO:return blobs.read(key)
    r=blobs.get_object(bucket,key)
    try:return r.read()
    finally:r.close();r.release_conn()
def request_json(url,payload=None,token='',timeout=6,method=None):
    parts=urlsplit(url)
    if parts.scheme!='https' and not (parts.scheme=='http' and (parts.hostname in ('127.0.0.1','localhost','::1') or (CONTAINER and parts.netloc=='vectors:8080'))):raise ValueError('requires TLS')
    if (LOCAL_DEMO and parts.hostname=='127.0.0.1' and parts.path=='/LLM'
            and parts.scheme=='http' and parts.port and payload is not None
            and method in (None,'POST') and token and token==env('INTERNAL_TOKEN')
            and url==LOCAL_ENDPOINTS.get('LLM')):
        from demo.gateway.transport import post
        return post(parts.port,parts.path,js(payload).encode(),token,timeout)
    headers={'Content-Type':'application/json'}
    if token:headers['Authorization']='Bearer '+token
    req=urllib.request.Request(url,data=None if payload is None else js(payload).encode(),headers=headers,method=method)
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*a,**k):return None
    with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(req,timeout=timeout) as resp:
        return json.loads(resp.read(4194304) or b'{}')
def remote(name,d,timeout=10):
    require(env(name),'尚未配置 '+name+' 端点',503)
    try:
        return request_json(env(name),d,env(name+'_TOKEN'),timeout)
    except (OSError,ValueError,TypeError) as exc:
        raise HTTPException(503,'接口暂不可用，请核对服务或改用手动输入') from exc
def vector(path,payload=None,method=None):
    return request_json(('http://vectors:8080/v1/' if CONTAINER else 'http://127.0.0.1:23963/v1/')+path,payload,env('VECTOR_KEY'),timeout=90 if path=='schema' else 6,method=method)
def grams(t):
    s=re.sub(r'\W','',t.lower())
    return set(s[n:n+2] for n in range(max(1,len(s)-1)))|set(re.findall('[a-z0-9]{2,}',s))
def embed(t):
    if env('EMBED'):
        return remote('EMBED',{'model':env('EMBED_MODEL'),'input':mask(t)})['data'][0]['embedding']
    a=[0.0]*512
    for word in grams(t):
        x=int(digest(word)[:8],16);a[x%512]+=1.0 if x%1024<512 else -1.0
    mag=math.sqrt(sum(x*x for x in a)) or 1
    return [x/mag for x in a]
index_pointer=ROOT/'local'/('index-'+env('DB_PORT','23961')+'.json')
def active_index():
    if not index_pointer.exists():return 'MxEvidence'
    name=json.loads(index_pointer.read_text('utf8'))['active']
    if not re.fullmatch('MxEvidence(?:[0-9a-f]{24})?',name):raise ValueError('bad index')
    return name
def index(rid,text):
    if LOCAL_DEMO:return local_store.upsert_vector(rid,embed(text))
    vector('objects',{'class':active_index(),'id':str(uuid.uuid4()),'properties':{'docid':rid},'vector':embed(text)})
def recall(s):
    if LOCAL_DEMO:return local_store.nearest(embed(s))
    name=active_index()
    q='{Get{'+name+'(nearVector:{vector:'+js(embed(s))+'},limit:20){docid _additional{distance}}}}'
    ans=vector('graphql',{'query':q})
    return {x['docid']:1-x['_additional']['distance'] for x in ans['data']['Get'][name]}
def readiness():
    if LOCAL_DEMO:return local_store.status(tables)
    resp={}
    def sql():
        with transaction() as c:
            c.execute("SELECT COUNT(*) n FROM information_schema.tables WHERE table_schema=DATABASE()")
            return c.fetchone()['n']==len(tables)
    for k,func in [('MySQL',sql),('Redis',cache.ping),('MinIO',lambda:blobs.bucket_exists(bucket)),('Weaviate',lambda:vector('schema/'+active_index()).get('class')==active_index())]:
        try:resp[k]=bool(func())
        except Exception:resp[k]=False
    return resp
def bootstrap():
    require(all(len(env(k))>=16 for k in ('DB_KEY','STORE_KEY','CACHE_KEY','VECTOR_KEY','SIGN')),'请先执行 python -m ops.init_env')
    if LOCAL_DEMO:
        local_store.create(tables)
        return
    with transaction() as c:
        c.execute('SHOW TABLES')
        present={next(iter(x.values())) for x in c.fetchall()}
    missing=[i for i,name in enumerate(tables,1) if name not in present]
    if missing:
        from concurrent.futures import ThreadPoolExecutor,as_completed
        def create(i):
            with transaction() as c:c.execute(ddl(i))
        with ThreadPoolExecutor(max_workers=min(6,len(missing))) as pool:
            pending=[pool.submit(create,i) for i in missing]
            for n,future in enumerate(as_completed(pending),len(tables)-len(missing)+1):
                future.result()
                print(f'建表 {n:02d} / {len(tables)}',flush=True)
    cache.ping()
    if not blobs.bucket_exists(bucket):blobs.make_bucket(bucket)
    if not any(x['class']=='MxEvidence' for x in (vector('schema').get('classes') or [])):
        vector('schema',{'class':'MxEvidence','vectorizer':'none','properties':[{'name':'docid','dataType':['text']}]})
