from backend.dialogue import *
from backend import checkin, avatar
from backend import evaluation
from backend import identity
from backend import dispatch
from backend import portfolio
from backend import pipeline65
from backend.release_gate import require_ready
WEB=env('ENV') in ('preproduction','production')
COOKIE='__Host-mx' if WEB else 'mx'
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
import time
import logging
from backend import activity_log
logging.getLogger("pypdf").setLevel(logging.ERROR)
@asynccontextmanager
async def life(app):
    import asyncio
    from backend.maintenance import run
    if WEB:require_ready(env,LOCAL_DEMO)
    elif env('ENV') not in ('private',''):raise RuntimeError('未知运行环境')
    bootstrap();seed()
    if WEB:
        with transaction() as c:
            if env('ENV')=='production':
                from ops.regression import ready
                if not ready(c):raise RuntimeError('模型或知识版本尚未完成回归签核')
            for i in (7,9,12,13,74):
                c.execute(f"SELECT 1 FROM {tbl(i)} WHERE JSON_UNQUOTE(JSON_EXTRACT(data,'$.synthetic')) IN ('1','true') LIMIT 1")
                if c.fetchone():raise RuntimeError('禁止在 HTTPS 环境使用演示数据')
            if fetch(c,35,ref='sample-v1') or fetch(c,35,ref='world-v1'):raise RuntimeError('禁止演示库')
    gateway=None
    if LOCAL_DEMO:
        from demo.gateway.server import start
        gateway,services=start(MODEL_NAMES)
        LOCAL_ENDPOINTS.update(services)
        LOCAL_ENDPOINTS['LLM']='http://127.0.0.1:'+str(gateway.server_port)+'/LLM'
        from demo.__main__ import seed_samples
        seed_samples()
    async def scheduler():
        while True:
            try:
                await asyncio.to_thread(run)
                await asyncio.to_thread(pipeline65.scheduled)
                from backend.subscriptions import deliver
                await asyncio.to_thread(deliver)
                from backend.materials import refresh_job
                await asyncio.to_thread(refresh_job)
            except Exception as exc:print('maintenance:',type(exc).__name__)
            from backend.maintenance import due_reminders
            for _ in range(120):
                try:await asyncio.to_thread(due_reminders)
                except Exception as exc:print('reminders:',type(exc).__name__)
                await asyncio.sleep(30)
    activity_log.start()
    scheduled=asyncio.create_task(scheduler())
    sender=asyncio.create_task(dispatch.worker())
    try:yield
    finally:
        if LOCAL_DEMO:
            from demo.iphone import shutdown
            shutdown()
        scheduled.cancel();sender.cancel()
        await asyncio.gather(scheduled,sender,return_exceptions=True)
        await asyncio.to_thread(activity_log.stop)
        drain_pool()
        if gateway:
            gateway.shutdown()
            gateway.server_close()
            LOCAL_ENDPOINTS.clear()
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None,lifespan=life)
class RequestBoundary:
    """Apply request policy before dispatch and persist the outcome before sending headers."""
    def __init__(self,app):
        self.app=app

    async def __call__(self,scope,receive,send):
        if scope['type']!='http':
            return await self.app(scope,receive,send)
        import asyncio
        request=Request(scope,receive=receive)
        started=time.perf_counter()
        sent=False
        async def publish(message):
            nonlocal sent
            if message['type']=='http.response.start':
                sent=True
                status=message['status']
                from starlette.datastructures import MutableHeaders
                headers=MutableHeaders(scope=message)
                security_headers(request,headers,status)
                if activity_log.errors:headers['X-Audit-Status']='degraded'
                if status>=500 or time.perf_counter()-started>3:
                    try:await asyncio.to_thread(cache.setex,'error65' if status>=500 else 'slow65',300,'1')
                    except Exception:pass
                if status>=400 or not (scope['path'].startswith('/assets/') or scope['path']=='/api/ui_events'):
                    await asyncio.to_thread(activity_log.http,request,started,status)
            await send(message)
        try:
            refusal=await preflight(request)
            if refusal is not None:
                return await refusal(scope,receive,publish)
            await self.app(scope,receive,publish)
        except Exception as exc:
            if sent:raise
            print('request error:',type(exc).__name__,flush=True)
            await JSONResponse({'detail':'服务暂时不可用，请检查本机依赖或连接设置'},503)(scope,receive,publish)

app.add_middleware(RequestBoundary)

async def preflight(request):
    size=request.headers.get('content-length','')
    if request.method=='POST' and request.url.path=='/api/ui_events' and (not size.isdecimal() or len(size)>4 or int(size)>4096):
        return JSONResponse({'detail':'事件包过大'},413)
    if WEB:
        origin=env('PUBLIC_ORIGIN')
        if request.url.scheme!='https' or 'https://'+request.headers.get('host','')!=origin:
            return JSONResponse({'detail':'访问地址无效'},403)
        if request.method!='GET' and request.headers.get('origin')!=origin:
            return JSONResponse({'detail':'请从本站发起操作'},403)
        if request.method=='POST' and request.headers.get('content-type','').split(';')[0].strip()!='application/json':
            return JSONResponse({'detail':'仅支持 JSON'},415)
        if request.url.path.startswith('/api/'):
            from starlette.concurrency import run_in_threadpool
            addr=request.client.host if request.client else 'local'
            kind=request.url.path.split('/')[-1]
            category=kind if kind in ('register','sms_send','login','intake','chat','speak','voice','prospect') else 'other'
            try:
                key='web:'+digest(addr)+':'+category+':'+str(int(time.time())//60)
                count=await run_in_threadpool(cache.incr,key)
                if count==1:await run_in_threadpool(cache.expire,key,90)
            except Exception:return JSONResponse({'detail':'会话服务未就绪'},503)
            if count>{'login':20,'sms_send':6,'register':15,'intake':40,'voice':30,'speak':30,'prospect':30,'chat':90}.get(category,900):
                return JSONResponse({'detail':'请稍后再试'},429,headers={'Retry-After':'60'})
    elif request.url.hostname not in ('127.0.0.1','localhost'):return JSONResponse({'detail':'仅限本机'},403)
    if request.method!='GET':
        if request.headers.get('x-mx')!='1' or request.headers.get('origin',str(request.base_url).rstrip('/'))!=str(request.base_url).rstrip('/'):return JSONResponse({'detail':'请求来源无效'},403)
        if len(size)>12 or not size.isdecimal() or int(size)>8500000:return JSONResponse({'detail':'请使用 6 MB 以内的文件'},413)

def security_headers(request,headers,status):
    if request.scope['path'].startswith('/assets/') and status in (200,304):
        headers['Cache-Control']='public, max-age=86400' if request.url.path in ('/assets/hero.png','/assets/programs.png') else 'private, max-age=0, must-revalidate'
    else:headers['Cache-Control']='no-store'
    if WEB:
        headers['Strict-Transport-Security']='max-age=31536000'
        headers['Permissions-Policy']='camera=(), geolocation=(self), microphone=(self)'
    headers['X-Content-Type-Options']='nosniff'
    headers['Referrer-Policy']='no-referrer'
    headers['Content-Security-Policy']="default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; media-src 'self' blob:; img-src 'self' data:"
# Production assets are immutable. A local edit must invalidate both encodings.
from functools import lru_cache
import gzip

STATIC={'workbench.js','workbench.css','folio.js','folio.css','account.js','account.css','favicon.png','apple-touch-icon.png','hero.png','programs.png','audit.js','studio.css','extension.js','adaptive.css','app.js','visit.js','style.css','workspace.css','enhance.js','enhance.css','echarts.min.js','promo-de.svg','promo-sg.svg','promo-uk.svg','promo-us.svg','event-open.svg','event-lecture.svg','event-lab.svg'}

def asset_data(filename,compressed):
    path=ROOT/'web'/filename
    if LOCAL_DEMO:
        stat=path.stat()
        return cached_asset(path,compressed,stat.st_mtime_ns,stat.st_size)
    return cached_asset(path,compressed,None,None)

@lru_cache(maxsize=64)
def cached_asset(path,compressed,modified,size):
    payload=path.read_bytes()
    if compressed:payload=gzip.compress(payload,compresslevel=6,mtime=0)
    return payload,'"'+digest(payload)+'"'

@app.get('/')
async def home():
    return Response(asset_data('index.html',False)[0],media_type='text/html')

@app.get('/favicon.ico')
async def icon():
    return Response(asset_data('favicon.png',False)[0],media_type='image/png')

@app.get('/assets/{filename}')
async def asset(filename:str,request:Request):
    require(filename in STATIC,'资源不存在',404)
    ext=filename.rsplit('.',1)[1]
    gzip_ok=any(s.strip()=='gzip' for s in request.headers.get('accept-encoding','').split(','))
    compressed=ext not in ('png','jpg','jpeg','webp') and gzip_ok
    data,etag=asset_data(filename,compressed)
    headers={'ETag':etag,'Vary':'Accept-Encoding'}
    if request.headers.get('if-none-match')==etag:return Response(status_code=304,headers=headers)
    if compressed:headers['Content-Encoding']='gzip'
    return Response(data,headers=headers,media_type={'js':'text/javascript','css':'text/css','png':'image/png','svg':'image/svg+xml','jpg':'image/jpeg','jpeg':'image/jpeg','webp':'image/webp'}[ext])
def new_session(response,u,epoch=0):
    token=secrets.token_urlsafe(36);key=digest(token)
    cache.setex('epoch:'+key,28800,str(epoch))
    cache.setex('auth:'+key,28800,u)
    response.set_cookie(COOKIE,token,max_age=28800,httponly=True,samesite='strict',secure=WEB or env('HTTPS')=='1')
    return key
def session(request,response):
    sid=digest(request.cookies.get(COOKIE,''));u=cache.get('auth:'+sid)
    if not u:
        require(request.method=='GET' or request.url.path=='/api/login','会话已过期，请刷新',401)
        u='visitor-'+uid();sid=new_session(response,u)
    request.state.actor=u
    return u,sid
def pwdhash(password,salt):
    return Scrypt(salt=salt.encode(),length=32,n=2**15,r=8,p=1).derive(password.encode()).hex()
def public(x):
    return {k:v for k,v in x.items() if k not in ('raw','object','note','phone','email','hash','salt','avatar','userpass','checksum','subject','factor','epoch','lastStep')}
def settings(c,u,r,op,d):
    allowed(r,{'admin'})
    if op=='account':
        name=field(d,'name',28);role=field(d,'role')
        require(re.fullmatch('[a-z][a-z0-9_]{2,27}',name) and role in ROLES and role!='guest' and name not in ROLES,'请核对新账号和角色')
        require(role!='admin','管理员由独立配置维护',403)
        password=field(d,'password',100)
        from backend.accounts import valid_password
        require(password==d['password'] and valid_password(password),'密码须为 8–100 位，且同时包含字母和数字，首尾无空格')
        teacher=(d.get('teacher') or 'care') if role=='student' else ''
        if WEB and role=='student':require(teacher!='care','请指定实名辅导老师')
        if role=='student':require(isinstance(teacher,str) and persona(c,teacher)=='care','请选择有效的辅导老师')
        salt=uid()
        put(c,2,name,'启用',dict(role=role,title=field(d,'title',30),team=field(d,'team',40),special=field(d,'special',100),contact='站内联系',teacher=teacher,hash=pwdhash(password,salt),salt=salt),name)
    if op=='destination_draft':
        require(not LOCAL_DEMO,'演示模式使用合成项目',403)
        from backend.destinations import title
        k=field(d,'country',12)
        require(k in TRACKS,'不支持的目的地')
        majors=[mask(m.strip()) for m in field(d,'majors',180).replace('，',',').split(',') if m.strip()]
        backgrounds=[v.strip() for v in field(d,'backgrounds',100).replace('，',',').split(',') if v.strip()]
        require(1<=len(majors)<=8 and backgrounds and set(backgrounds)<={'高中毕业','中职毕业','本科毕业','大专毕业','中专毕业'},'请核对专业和学历')
        info=dict(title=title(k),country=k,majors=majors,backgrounds=backgrounds,
                  detail=mask(field(d,'detail',400)),scope='公共',source=mask(field(d,'source',120)),until=when(d,'until'))
        require(info['until']>=day(),'项目有效期已过')
        return {'id':put(c,9,u,'待审核',info)}
    if op=='kb':
        scope=field(d,'scope');require(scope in ['公共','员工','学员'],'权限错误')
        info=dict(title=mask(field(d,'title')),detail=mask(field(d,'detail',3000)),scope=scope,source=mask(field(d,'source')),until=when(d,"until"))
        return {'id':put(c,9,u,'待审核',info)}
    if op=='publish':
        x=must(c,9,d.get('id'))
        if x['state']=='已发布':state='已下架'
        else:
            require(not x.get('until') or x['until']>=day(),'资料过期')
            content=x['title']+' '+x['detail']+' '+x.get('source','')+' '+' '.join(x.get('majors',[]))
            require(not re.search(BLOCK,content,re.I) and not any(word.strip() in content for word in env('BLOCKLIST').split('|') if word.strip()),'请先清理风险信息')
            index(x['rid'],x['title']+' '+x['detail']);state='已发布'
        if x.get('country') in TRACKS and x.get('majors'):
            k=x['country']
            ref='approved:'+k
            existing=fetch(c,12,ref=ref,lock=True)
            if state=='已发布':
                require(not existing or existing['state']!='上架' or existing['until']<day(),'请先下架该目的地已有版本',409)
                data={key:x[key] for key in ('country','title','majors','backgrounds','detail','source','until')}
                data.update(publication=x['rid'],special=' · '.join(x['majors']),group='国际教育')
                if existing:change(c,12,existing,'上架',data)
                else:put(c,12,u,'上架',data,ref)
            elif existing and existing.get('publication')==x['rid']:change(c,12,existing,'下架')
        change(c,9,x,state)
        put(c,72,u,state,{'document':x['rid'],'version':x['revision']})
    if op=='send':
        x=must(c,36,d.get('id'),['待投递','待重试'])
        name=x['owner'];require(name in ['CRM','OA','SIS','ERP','NOTIFY'] and env(name),'尚未配置目标端点',503)
        try:
            resp=remote(name,dict(event=x['rid'],target=x['target'],kind=x['kind']))
            done=resp.get('accepted') is True
        except Exception:done=False
        change(c,36,x,'已投递' if done else '待重试',{'attempts':x.get('attempts',0)+1})
        return {'message':'对方已确认接收' if done else '未获回执，保留重试'}
def assessment_page(c,u,r,page,batch,size=20):
    if r=='guest':
        require(not batch,'访客没有已保存的批次',403)
        return [],False
    params=[]
    where=['state <> %s']
    params.append('已归档')
    if r not in BOSS:
        where.append('owner = %s');params.append(u)
    if batch:
        require(re.fullmatch('[a-f0-9]{24}',batch),'批次号无效')
        parent=fetch(c,73,batch)
        require(parent and (r in BOSS or parent['owner']==u),'无权查看此批次',403)
        where.append("JSON_UNQUOTE(JSON_EXTRACT(data,'$.batch'))=%s")
        params.append(batch)
    fields="rid,owner,state,created,updated,revision,JSON_REMOVE(data,'$.raw','$.subject') AS data"
    order="CAST(JSON_EXTRACT(data,'$.number') AS UNSIGNED),rid" if batch else "created DESC,rid DESC"
    params.append((page-1)*size)
    c.execute(f"SELECT {fields} FROM {tbl(74)} WHERE {' AND '.join(where)} ORDER BY {order} LIMIT {size+1} OFFSET %s",params)
    result=c.fetchall()
    return [public(record(x)) for x in result[:size]],len(result)>size
def query(c,u,r,view,page=1,batch='',brief=False,part='',size=0,*,account):
    if view=='profile':
        from backend.profile import details
        require(r!='guest','请先登录',403)
        return details(account)
    if r=='care':
        require(view in {'base','study','help','applications'},'老师仅可访问学员工作台',403)
    def get(i,roles=(),state=None):
        records=rows(c,i,None if r in roles else u,state)
        if i in STUDENT_TABLES:records=assigned(c,u,r,records)
        return [public(x) for x in records if x['state']!='已归档']
    if view=='evaluation':return evaluation.view(c,r)
    if view=='offers':return portfolio.catalogue(c,u,r)
    if view=='applications':return portfolio.applications(c,u,r)
    if view=='ops':return dispatch.view(c,r)
    if view=='security':return identity.security(c,u,r)
    if view=='base':
        who=None if r in EMP else u
        c.execute(f"SELECT * FROM {tbl(12)} WHERE state=%s AND JSON_EXTRACT(data,'$.series') IS NULL ORDER BY created DESC",('上架',))
        docs=[p for p in map(record,c.fetchall()) if not p.get('until') or p['until']>=day()]
        active=[p['country'] for p in docs if p.get('country') in TRACKS]
        info=dict(auditTag=activity_log.ticket(u),demo=LOCAL_DEMO,httpsMode=WEB,trial=env('DB_PORT')=='23965' and not LOCAL_DEMO,user=u if r!='guest' else '',role=r,label=ROLES[r],projects=docs,countries=list(CORE)+[k for k in TRACKS if k in active],day=day(),asr=bool(env('ASR')),tts=bool(env('TTS')),tasks=get(25,state='待办'),notices=get(31),alerts=get(20,BOSS) if r in CARE else [],cases=get(75) if r in EMP-LEADS else [])
        if account:info['avatar']=account.get('avatar','')
        if r=='care':
            info.update(projects=[],countries=[],cases=[])
        if r=='admin':
            c.execute(f"SELECT COUNT(*) n FROM {tbl(2)} WHERE state=%s",('待审核',))
            info['waiting']=c.fetchone()['n']
        if r=='student':info['checkin']=checkin.status(c,u)
        if r in CARE:
            if r in BOSS:
                # Count in the database instead of decoding every complaint and leave form.
                c.execute(f'''SELECT
                    (SELECT COUNT(*) FROM {tbl(17)} WHERE state=%s) AS leave_n,
                    (SELECT COUNT(*) FROM {tbl(21)} WHERE state IN (%s,%s)) AS feedback_n''',
                    ('待审批','待处理','重新打开'))
                counts=c.fetchone()
                info['pending']={'待审批':counts['leave_n'],'待处理反馈':counts['feedback_n']}
            else:
                info['pending']={'待审批':sum(1 for x in rows(c,17,state='待审批',limit=None) if x.get('teacher','care')==u),
                                 '待处理反馈':sum(x['state'] in ('待处理','重新打开') for x in assigned(c,u,r,rows(c,21,limit=None)))}
        if r in LEADS:info['cases']=[x for x in get(75,BOSS) if x['title'] in ('要求人工','连续未解决')]
        return info
    if view=='events':return dict(events=rows(c,13,state='开放'),bookings=get(14,LEADS))
    if view=='assess':
        allowed(r,LEADS|CLIENT|{'guest'})
        items,more=assessment_page(c,u,r,page,batch,size or 20)
        return dict(offers=portfolio.catalogue(c,u,r)['offers'],items=items,page=page,more=more,batch=batch,permissions=[{'rid':x['rid'],'title':x['title'],'state':x['state']} for x in rows(c,64,u)])
    if view=='leads':return pipeline65.crm(c,u,r,page,batch,part,size or 50)
    if view=='cohort':return pipeline65.snapshot(c,u,r,batch=='sample')
    if view=='daily':
        allowed(r,EMP)
        teams={g['value'] for g in identity.live(c,u) if g['scope']=='部门'}
        data=[public(x) for x in rows(c,23,None if teams or r in BOSS else u,limit=None)
            if x['state']!='已归档' and (x['owner']==u or x['state']=='已提交' and (r in BOSS or x.get('team') in teams))]
        if teams:audit(c,u,'部门日报查阅',str(len(data)))
        return dict(daily=data)
    if view=='team':
        allowed(r,EMP)
        return dict(team=[public(x) for x in rows(c,2,state='启用') if x['role'] in EMP],org=rows(c,3))
    if view=='study':
        allowed(r,CARE|{'student'});return dict(grades=get(16,CARE),progress=get(22,CARE),deadlines=get(30,CARE))
    if view=='help':
        allowed(r,CLIENT|EMP)
        mood=[{k:v for k,v in x.items() if k not in ('tag','score','level','risk','riskLevel')} for x in get(19)] if r=='student' else get(19)
        data=dict(leave=[x for x in get(17,CARE) if r!='care' or x.get('teacher','care')==u],complaint=get(21,CARE),mood=mood)
        if r in CARE:data['care']=checkin.overview(c,r,u)
        return data
    if view=='orders':
        allowed(r,CLIENT|EMP)
        orders=[public(x) for x in rows(c,44,limit=None) if x['owner']==u or r in BOSS|{'finance'} or x.get('handler')==u or (r=='care' and x.get('teacher')==u and fetch(c,2,ref=x['owner']).get('teacher','care')==u) or (not x.get('handler') and r in LEADS)]
        ids={x['rid'] for x in orders}
        return dict(orders=orders,fees=[x for x in get(47,EMP) if x['order'] in ids and (x['due']>=day() or x['state']=='核验通过')],standards=get(46,BOSS|{'finance'}) if r in BOSS|{'finance'} else [])
    if view=='reports':
        allowed(r,BOSS)
        # Only the latest document is rendered. Never materialise the previous 19 bodies.
        if brief:
            c.execute(f"""SELECT rid,created,JSON_UNQUOTE(JSON_EXTRACT(data,'$.title')) AS title
                          FROM {tbl(26)} WHERE state<>%s ORDER BY created DESC,rid DESC LIMIT 20""",('已归档',))
            history=c.fetchall()
            reports=[public(fetch(c,26,rid=history[0]['rid']))] if history else []
        else:
            reports=get(26,BOSS)
            history=[{key:x[key] for key in ('rid','title','created')} for x in reports[:20]]
        return dict(reports=reports,weights=get(70,BOSS),history=history,
                    subscriptions=rows(c,27,owner=u,state='启用'))
    if view=='admin':
        allowed(r,{'admin'})
        from backend.accounts import roster
        from backend import manual_sms
        return dict(**roster(c),relay=manual_sms.overview(),availableCountries=list(TRACKS),health=readiness(),models=ROUTES,names=MODEL_NAMES,docs=get(9,{'admin'}),audit=[public(x) for x in rows(c,35,limit=25) if x['state']!='已归档'],events=get(36,{'admin'}),checks={k:bool(env(k)) for k in ('MODELS','EMBED','ASR','TTS','OCR','CRM','OA','SIS','ERP','NOTIFY','POLICY')})
    if view=='logs':
        allowed(r,BOSS)
        return dict(activity=activity_log.recent(),audit=[public(x) for x in rows(c,35,limit=100) if x['state']!='已归档'],health=readiness())
    raise HTTPException(404,'未知模块')
@app.get('/my-avatar/{token}')
def my_avatar(token:str,request:Request,response:Response):
    u,sid=session(request,response)
    with transaction(readonly=True) as c:
        account=identity.session_account(c,u,sid)
        require(account,'请先登录',403)
        require(account.get('avatar')==token,'头像不可用',404)
        image=getfile(avatar.key(token))
    return Response(image,media_type='image/jpeg')

@app.get('/school-image/{rid}')
def school_image(rid:str,request:Request,response:Response):
    require(re.fullmatch('[a-f0-9]{24}',rid),'图片不可用',404)
    u,sid=session(request,response)
    with transaction(readonly=True) as c:
        image=portfolio.picture(c,rid,identity.validate(c,u,sid))
    return Response(image,media_type='image/jpeg')

@app.get('/api/{view}')
def read(view:str,request:Request,response:Response,page:int=1,batch:str='',brief:bool=False,part:str='',size:int=0):
    require(size in (0,10),'每页数量无效')
    require(1<=page<=1000000,'页码超出范围')
    u,sid=session(request,response)
    with transaction(readonly=view in ('reports','events','offers','leads','assess','base')) as c:
        account=identity.session_account(c,u,sid)
        role=account['role'] if account else 'guest'
        data=query(c,u,role,view,page,batch,brief,part,size,account=account)
    response.body=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'),
                             default=lambda x:x.isoformat()).encode()
    response.status_code=200
    response.headers['content-type']='application/json'
    response.headers['content-length']=str(len(response.body))
    return response
def action(c,u,r,op,d,sid):
    if op in ('profile_save','phone_change','password_change'):
        from backend.profile import update
        return update(c,u,r,op,d,sid)
    if r=='care':
        require(op in {'chat','speak','voice','grade','progress','deadline','edit','remove','approve',
                        'reply','complaint','close','sync','apply_progress','apply_download','forget','task','custom_reminder'},
                '老师仅可处理学员相关事项',403)
        if op in ('edit','remove'):require(d.get('kind')=='grade','老师只能编辑本班成绩',403)
        if op=='complaint':require(d.get('student'),'请指定所负责的学生',422)
        if op=='sync':teacher_access(c,u,r,field(d,'student',28))
    if op in ('shortcut_config','shortcut_start','shortcut_stop'):
        require(LOCAL_DEMO and r=='admin','仅本机管理员可操作',403)
        from demo.iphone import manage
        return manage(c,u,r,sid,op,d)
    if op in ('sms_preview','sms_confirm','sms_cancel'):
        from backend import manual_sms
        return manual_sms.manage(c,u,r,op,d)
    if op=='account_review':
        from backend.accounts import decide
        return decide(c,u,r,d)
    if op in ('case_add','case_run'):return evaluation.manage(c,u,r,op,d)
    if op in ('channel_spend','refresh_cohort'):return pipeline65.manage(c,u,r,op,d)
    if op in ('offer_create','offer_review'):return portfolio.offer(c,u,r,op,d)
    if op in ('apply_start','apply_upload','apply_download','apply_share','apply_revoke','apply_progress'):return portfolio.application(c,u,r,op,d)
    if op in ('retry_event','set_duty'):return dispatch.manage(c,u,r,op,d)
    if op in ('mfa_begin','mfa_confirm','access_request','access_review','access_revoke'):return identity.identity(c,u,r,op,d,sid)
    if op in ('material_pack','policy_refresh'):
        allowed(r,{'admin'})
        if op=='policy_refresh':
            from backend.materials import refresh
            return refresh(c,u)
        require(not WEB,'仅限本地环境',403)
        from demo.fixtures.materials import import_pack
        return import_pack(c,u)
    if op=='message':
        allowed(r,EMP)
        target=field(d,'id',28)
        employee=fetch(c,2,ref=target)
        require(employee and employee['state']=='启用' and employee['role'] in EMP and target!=u,'请选择通讯录中的同事')
        slow('message:'+sid)
        notify(c,target,'来自 '+u+' · '+mask(field(d,'detail',300)),uid())
        return {'message':'已发送到对方的消息待办'}
    if op=='parse_note':
        allowed(r,EMP)
        from backend.intents import daily,lead_fields
        text=field(d,'text',1800)
        if d.get('kind')=='daily':
            return {'detail':'\n'.join(k+'　'+v for k,v in daily(mask(text)).items())}
        allowed(r,LEADS)
        require(d.get('kind')=='prospect','请选择草稿类型')
        return lead_fields(text)
    if op=='custom_reminder':
        allowed(r,CLIENT|EMP)
        title=mask(field(d,'title',80) or '提醒事项')
        due=when(d)
        clock=field(d,'time',5)
        if clock:require(re.fullmatch(r'([01][0-9]|2[0-3]):[0-5][0-9]',clock),'提醒时间应为 HH:MM')
        require(due<='2099-12-31' and due+' '+clock>now().strftime('%Y-%m-%d %H:%M'),'请设置未来的提醒时间')
        key='custom:'+digest(u+':'+title+':'+due+':'+clock)
        val=dict(title=title,due=due,time=clock,personal=True,student=u)
        old=fetch(c,25,ref=key,lock=True)
        if old:change(c,25,old,'待办',val)
        else:put(c,25,u,'待办',val,key)
        return {'message':'已创建提醒 · '+due+' '+val['time']}
    if op=='reminder':
        allowed(r,{'student'})
        x=link(c,30,d.get('id'),u,r,set(),['已发布'])
        due=when(d)
        require(day()<=due<=x['due'],'提醒日期须在今天至截止日之间')
        key='remind:'+x['rid']
        old=fetch(c,25,ref=key,lock=True)
        val=dict(title='自定提醒 · '+x['title'],target=x['rid'],due=due,custom=True)
        if old:change(c,25,old,'待办',val)
        else:put(c,25,u,'待办',val,key)
        if due==day():ensure(c,31,key+due,u,'未读',dict(title=val['title'],topic=x['rid']))
        return {'message':'已设置提醒 · '+due}
    if op=='analysis':
        allowed(r,LEADS|CLIENT)
        x=link(c,74,d.get('id'),u,r,BOSS)
        summary=model(c,'研判',u,'简短分析所选路径，指出下一步待核验信息。',x['plans'])
        return {'message':summary or '。'.join(p['title']+'，'+p['status']+'，'+p['minus'] for p in x['plans'])}
    if op=='intake':
        allowed(r,LEADS|CLIENT|{'guest'});slow('upload:'+sid)
        require(d.get('consent') is True,'请先确认授权')
        return intake(c,u,r,d)
    if op in ('checkin_toggle','checkin_preview'):return checkin.manage(c,u,r,op,d)
    if op=='chat':
        result=chat(c,u,r,d,sid)
        if r=='student':checkin.remember(c,u,now())
        return result
    if op=='forget':
        cache.delete('ctx:'+sid)
        x=fetch(c,6,ref=u)
        if x:change(c,6,x,d={'interest':''})
        return
    if op=='recheck':
        allowed(r,LEADS|CLIENT)
        x=link(c,74,d.get('id'),u,r,BOSS,['待复核'])
        raw=field(d,'text',30000)
        versions=rows(c,70,state='生效',limit=1)
        previous=x['plans'][0].get('offer')
        if previous:
            active=next((p for p in portfolio.catalogue(c,u,r)['offers'] if all(p[k]==previous[k] for k in ('country','school','major','term'))),None)
            require(active,'项目已失效，请重新选择',409)
            plans=portfolio.matched(active,raw)
        else:plans=assessment(raw,versions[0]['weights'] if versions else None,approved=published_tracks(c))
        version=versions[0]['rid'] if versions else '2026.12'
        change(c,74,x,d={'raw':seal(raw),'plans':plans,'version':version})
        put(c,37,u,'更正',dict(item=x['rid'],plans=plans,version=version))
        return {'message':'已根据更正资料重算'}
    if op=='voice':
        slow('audio:'+sid)
        decode(d.get('base64',''))
        return {'text':field(remote('ASR',{'base64':d['base64'],'format':field(d,'format',80)},50),'text',4000)}
    if op=='speak':
        slow('tts:'+sid)
        return {'audio':remote('TTS',{'text':mask(field(d,'text',1400))},45)['base64']}
    if op in ('prospect','claim','follow','contact','leadedit','finish','withdraw'):return sales(c,u,r,op,d)
    if op in ('activity','book','cancel','order','advance','fee','publishfee','verifyfee'):return operate(c,u,r,op,d)
    if op=='sync':
        from backend.insights import sync_external
        return sync_external(c,u,r,d)
    if op=='report_download':
        allowed(r,BOSS)
        result=must(c,26,d.get('id'))
        audit(c,u,'导出经营报告',result['rid'])
        return result
    if op=='report':return report(c,u,r,d)
    if op in ('report_open','subscribe','unsubscribe','schedule_run'):
        from backend.subscriptions import manage
        return manage(c,u,r,op,d)
    if op in ('knowledge_import','knowledge_search'):
        from backend.knowledge_web import handle
        return handle(c,u,r,op,d)
    if op=='weights':return tune(c,u,r,d)
    if op in ('kb','publish','account','send','destination_draft'):return settings(c,u,r,op,d)
    return service(c,u,r,op,d)
@app.post('/api/{op}')
def submit(op:str,d:dict,request:Request,response:Response):
    u,sid=session(request,response)
    if op=='ui_events':return activity_log.client(u,d)
    for key,value in d.items():
        require(isinstance(value,(str,int,float,bool)) or value is None,'不接受嵌套字段')
        if key in ('id','name','text','base64','channel','phone','detail','alias','interest','title','status','role','kind','student'):
            require(isinstance(value,str),'字段需为文本 · '+key)
    with avatar.pending() as files,transaction() as c:
        if WEB and op in ('material_pack',):raise HTTPException(403,'外部环境禁止导入演示包')
        if op=='demo_login':raise HTTPException(403,'请使用账号和密码登录')
        if op=='sms_send':
            from backend import sms
            if d.get('purpose')=='profile':
                require(identity.validate(c,u,sid)!='guest','请先登录',403)
                return sms.send(c,u,d,owner=identity.sms_owner(fetch(c,2,ref=u)))
            return sms.send(c,u,d)
        if op=='register':
            slow('signup:'+digest(request.client.host if request.client else 'local'))
            from backend.accounts import register
            return register(c,u,d)
        if op in ('login','logout'):
            name='visitor-'+uid()
            if op=='login':
                require(set(d)<={'name','password','otp'},'登录不可指定身份')
                name=field(d,'name',30)
                if int(cache.get('login:'+digest(name)) or 0)>=15:raise HTTPException(429,'尝试频繁，请稍后再试')
                password=field(d,'password',120);require(password==d['password'],'账号或密码不正确',401);x=fetch(c,2,ref=name,lock=True)
                ok=bool(x and x['state'] in ('启用','待审核') and identity.password_matches(x,password))
                if WEB and name in ROLES and name!='admin':ok=False
                failures='login:'+digest(name)
                if not ok:slow(failures)
                require(ok,'账号或密码不正确',401)
                require(x['state']=='启用','申请正在审核，管理员分配身份后即可登录',403)
                if identity.factor(x):slow('otp:'+digest(name))
                identity.second(c,x,d)
                audit(c,name,'登录','web')
            if op!='logout':request.state.actor=name
            cache.delete('auth:'+sid,'ctx:'+sid,'epoch:'+sid,'pending:'+sid);new_session(response,name,0 if op=='logout' else identity.session_version(x));return {'ok':True}
        role=identity.validate(c,u,sid)
        rid=request.headers.get('x-request-id','')
        if rid:
            require(re.fullmatch('[a-z0-9-]{10,50}',rid),'请求编号异常')
            put(c,35,activity_log.alias(u),'受理',dict(action=op if op in activity_log.ACTIONS else 'other',target=activity_log.alias(d.get('id',''))),'req:'+activity_log.alias(sid+':'+rid))
        if op in ('avatar_save','avatar_remove'):
            from backend.profile import update
            result=update(c,u,role,op,d,sid,files)
        else:
            result=action(c,u,role,op,d,sid)
        if op=='password_change':
            cache.delete('auth:'+sid,'ctx:'+sid,'epoch:'+sid,'pending:'+sid)
            response.delete_cookie(COOKIE,httponly=True,samesite='strict',secure=WEB or env('HTTPS')=='1')
        if not rid and role!='guest':audit(c,u,op if op in activity_log.ACTIONS else 'other',d.get('id',''))
        return result or {'ok':True}
