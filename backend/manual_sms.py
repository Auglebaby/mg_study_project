"""Single-process, local administrator handoff. No carrier access or phone pairing."""
import base64, io, json, re, secrets, time
from threading import Lock
from backend.storage import LOCAL_DEMO,env,require,firm_uid,cache,audit,mask
from backend.business import seal,reveal

_jobs={}
_lock=Lock()

def line():
    suffix=env('SMS_IPHONE_SUFFIX')
    return suffix if LOCAL_DEMO and re.fullmatch('[0-9]{4}',suffix) else ''

def prune():
    for key in list(_jobs):
        if _jobs[key]['expires']<=time.monotonic():del _jobs[key]

def enqueue(phone,code,purpose,owner):
    with _lock:
        prune()
        key=firm_uid('relay:'+phone+':'+purpose+':'+owner)
        require(key in _jobs or len(_jobs)<20,'发信队列已满，请稍后再试',429)
        require(not _jobs.get(key,{}).get('pair'),'任务已被手机领取，请先确认或取消',409)
        _jobs[key]=dict(id=secrets.token_hex(12),expires=time.monotonic()+300,
                        recipient=firm_uid('recipient:'+phone),purpose=purpose,owner=owner,label=phone[:3]+'****'+phone[-4:],payload=seal(phone+code),opened=False)

def overview():
    if not line():return None
    from demo.iphone import status
    pairing=status()
    with _lock:
        prune()
        return dict(suffix=line(),shortcut=pairing,jobs=[dict(id=x['id'],claimed=bool(x.get('pair')),label=x['label'],purpose=x['purpose'],
                    remaining=max(0,int(x['expires']-time.monotonic()))) for x in _jobs.values()])

def message(job):
    raw=reveal(job['payload'])
    phone,code=raw[:11],raw[11:]
    action='更换手机号' if job['purpose']=='profile' else '注册'
    return phone,code,f'【镁学服务】{action}验证码 {code}，5 分钟内有效。请勿转发。如非本人操作请忽略。'


def activate(key,job):
    from backend.sms import TTL,_code_key
    phone,code,_=message(job)
    purpose=job['purpose']
    cache.setex(_code_key(phone,purpose,job['owner']),TTL,json.dumps(dict(
        h=firm_uid(phone+':'+purpose+':'+code),exp=time.time()+TTL)))
    del _jobs[key]
    return '已记录人工发送，验证码生效 5 分钟。未核实运营商送达。'


def disconnect(tag):
    # A claimed message may already have been sent. Never offer it a second time.
    with _lock:
        for key,job in list(_jobs.items()):
            if job.get('pair')==tag:del _jobs[key]


def shortcut(c,user,tag,recipient,action,rid):
    with _lock:
        prune()
        held=next(((k,j) for k,j in _jobs.items() if j.get('pair')==tag),None)
        if action=='next':
            if held:
                return dict(status='pending',message='已有一条任务待确认，请回到电脑核对。不要重复发送。')
            for job in _jobs.values():
                if job.get('pair') or job['opened'] or job['recipient']!=recipient:continue
                if job['expires']-time.monotonic()<30:continue
                phone,_,body=message(job)
                audit(c,user,'shortcut_next',job['id'])
                job['pair']=tag
                return dict(status='ready',message='请核对收件号码、发信线路及短信正文',id=job['id'],
                            phone=phone,body=body,suffix=line(),remaining=int(job['expires']-time.monotonic()))
            return dict(status='empty',message='此测试号码暂无可领取的任务，请先请求验证码。')
        require(action in ('sent','cancel') and held and held[1]['id']==rid,'任务已过期或已处理',409)
        key,job=held
        audit(c,user,'shortcut_'+action,rid)
        if action=='cancel':
            del _jobs[key]
            return dict(status='cancelled',message='本次任务已取消，验证码未生效。')
        return dict(status='confirmed',message=activate(key,job))


def manage(c,u,r,op,d):
    require(r=='admin' and line(),'仅本机发信管理员可操作',403)
    with _lock:
        prune()
        key=next((k for k,v in _jobs.items() if v['id']==d.get('id')),None)
        require(key is not None,'请求已过期或已处理',409)
        job=_jobs[key]
        audit(c,u,op,job['id'])
        if op=='sms_cancel':
            del _jobs[key]
            return dict(message='已取消')
        if op=='sms_preview':
            require(not job.get('pair'),'快捷指令已领取，请勿重复发送',409)
            phone,_,body=message(job)
            import qrcode
            image=qrcode.make(phone+'\n'+body,box_size=6,border=4)
            output=io.BytesIO()
            image.save(output,format='PNG')
            job['opened']=True
            return dict(qr=base64.b64encode(output.getvalue()).decode(),suffix=line(),
                        phone=phone,body=body,remaining=max(1,int(job['expires']-time.monotonic())))
        require(op=='sms_confirm' and (job['opened'] or job.get('pair')) and d.get('sent') is True,'请先在 iPhone 核对并发送',422)
        return dict(message=activate(key,job))
