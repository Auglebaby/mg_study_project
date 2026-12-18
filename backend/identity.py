"""Account lifecycle, scoped read grants and one-time second factor."""
from backend.business import *
import hmac,struct,time,base64

def otp(secret,step):
    raw=base64.b32decode(secret)
    mac=hmac.digest(raw,struct.pack('>Q',step),'sha1')
    i=mac[-1]&15
    return '%06d'%((int.from_bytes(mac[i:i+4],'big')&0x7fffffff)%1000000)

def verify_code(c,x,secret,code):
    step=int(time.time())//30
    require(isinstance(code,str) and re.fullmatch('[0-9]{6}',code),'请输入六位动态码',401)
    match=next((j for j in (step,step-1,step+1) if j>x.get('lastStep',-1) and hmac.compare_digest(otp(secret,j),code)),None)
    require(match is not None,'动态码无效、过期或已使用',401)
    return match

def factor(x):
    if x.get('factor'):return reveal(x['factor'])
    if env('ENV') in ('production','preproduction') and x['owner']=='admin':return env('ADMIN_TOTP')
    return ''

def second(c,x,d):
    secret=factor(x)
    if secret:
        step=verify_code(c,x,secret,d.get('otp'))
        change(c,2,x,d={'lastStep':step})

def password_matches(x,password):
    from backend.server import pwdhash
    if x.get('hash'):
        return secrets.compare_digest(x['hash'],pwdhash(password,x['salt']))
    if x['owner'] not in ROLES:return False
    bootstrap=env(x['owner'].upper()+'_PASS')
    return bool(bootstrap) and secrets.compare_digest(bootstrap.encode(),password.encode())


def session_version(x):
    # Business grants also use epoch. Password changes only invalidate login sessions.
    base=str(x.get('epoch',0))
    return base+':'+str(x['passwordVersion']) if x.get('passwordVersion') else base


def sms_owner(x):
    return digest(x['rid']+':'+session_version(x))


def check_session(x,sid):
    if not x or x['state']!='启用' or session_version(x)!=cache.get('epoch:'+sid):
        cache.delete('auth:'+sid,'ctx:'+sid,'epoch:'+sid)
        raise HTTPException(401,'账号或权限已变化，请重新登录')
    return x['role']

def session_account(c,u,sid):
    if u.startswith('visitor-'):return None
    x=fetch(c,2,ref=u)
    check_session(x,sid)
    return x

def validate(c,u,sid):
    account=session_account(c,u,sid)
    return account['role'] if account else 'guest'

def live(c,u):
    me=fetch(c,2,ref=u)
    return [x for x in rows(c,34,u,'有效',limit=None) if x.get('scope') in ('部门','项目') and x['until']>=day() and x.get('epoch')==me.get('epoch',0)]

def security(c,u,r):
    allowed(r,EMP|CLIENT)
    me=fetch(c,2,ref=u)
    result=dict(enabled=bool(factor(me)),grants=live(c,u))
    for grant in result['grants']:
        if grant['scope']=='项目':
            order=fetch(c,44,rid=grant['value'])
            if order:
                grant['progress']={k:order[k] for k in ('title','state','next','group')}
                audit(c,u,'项目进度查阅',grant['value'])
    if r in BOSS:
        result.update(users=[dict(name=x['owner'],role=x['role'],team=x['team'],state=x['state']) for x in rows(c,2,limit=None) if x['state'] in ('启用','停用')],
            pending=rows(c,33,state='待审批'),issued=[x for x in rows(c,34,state='有效',limit=None) if x.get('scope') in ('部门','项目') and x['until']>=day()],
            audit=[dict(actor=x['owner'],action=x.get('action'),target=x.get('target'),time=x['created']) for x in rows(c,35,limit=100) if x['state'] not in ('受理',)][:25])
    return result

def identity(c,u,r,op,d,sid):
    allowed(r,EMP|CLIENT)
    if op.startswith('mfa_'):
        me=fetch(c,2,ref=u,lock=True)
        require(not factor(me),'已启用动态码',409)
        slow('factor:'+sid)
        key='pending:'+sid
        if op=='mfa_begin':
            pw=field(d,'password',120)
            ok=pw==d['password'] and password_matches(me,pw)
            require(ok,'当前密码不正确',401)
            secret=base64.b32encode(secrets.token_bytes(20)).decode()
            cache.setex(key,300,seal(secret))
            return dict(secret=secret)
        value=cache.get(key)
        require(value,'请重新绑定',409)
        secret=reveal(value)
        step=verify_code(c,me,secret,d.get('otp'))
        change(c,2,me,d=dict(factor=value,lastStep=step,epoch=me.get('epoch',0)+1))
        cache.delete(key)
        audit(c,u,'启用动态码',u)
        return dict(relogin=True)
    allowed(r,BOSS)
    if op=='access_revoke':
        grant=must(c,34,d.get('id'),['有效'])
        require(grant.get('scope') in ('部门','项目'),'授权不存在')
        change(c,34,grant,'撤销')
        audit(c,u,'撤销临时权限',grant['rid'])
        return
    if op=='access_request':
        target=field(d,'target',28)
        kind=field(d,'kind')
        require(kind in ('停用','启用','调岗','部门','项目','重置动态码'),'未知请求')
        member=fetch(c,2,ref=target,lock=True)
        require(member and member['role']!='admin' and target!=u,'目标不可操作',403)
        require(member['state']==('停用' if kind=='启用' else '启用'),'账号状态已变化',409)
        data=dict(target=target,title=kind,detail=mask(field(d,'detail',120)),epoch=member.get('epoch',0))
        if kind in ('部门','项目','调岗'):
            require(member['role'] in EMP,'仅限员工')
            value=field(d,'scopeValue',60)
            if kind=='部门':require(any(x.get('team')==value and x['role'] in EMP for x in rows(c,2,state='启用',limit=None)),'部门不存在')
            if kind=='项目':must(c,44,value)
            data.update(value=value)
        if kind in ('部门','项目'):
            end=when(d,'until');require(day()<=end<=day(30),'临时授权最长30天')
            data.update(until=end)
        return dict(id=put(c,33,u,'待审批',data))
    req=must(c,33,d.get('id'),['待审批'])
    require(req['owner']!=u and req['target']!=u,'经办人、审批人及授权对象须不同',403)
    require(r=='admin' or persona(c,req['owner'])=='admin','须由管理员参与审批',403)
    status=field(d,'status')
    require(status in ('批准','驳回'),'无效结论')
    target=req['target'];kind=req['title']
    if status=='批准':
        member=fetch(c,2,ref=target,lock=True)
        require(member and member.get('epoch',0)==req['epoch'],'账号已变化，请重新申请',409)
        if kind in ('部门','项目'):
            require(req['until']>=day(),'请求已过期')
            put(c,34,target,'有效',dict(scope=kind,value=req['value'],until=req['until'],epoch=req['epoch'],request=req['rid'],reviewer=u))
        else:
            info=dict(epoch=req['epoch']+1)
            if kind=='调岗':info['team']=req['value']
            if kind=='重置动态码':info.update(factor='',lastStep=-1)
            if kind=='停用' and member['role']=='care':
                require(not any(x.get('teacher')==target for x in rows(c,2,state='启用',limit=None)),'请先移交名下学员',409)
            change(c,2,member,kind if kind in ('停用','启用') else member['state'],info)
            for item in rows(c,34,target,'有效',limit=None):
                if item.get('scope') in ('部门','项目'):change(c,34,item,'撤销')
        audit(c,u,'权限变更 · '+kind,target)
    change(c,33,req,status,dict(reviewer=u))
    notify(c,req['owner'],'权限申请已'+status,req['rid'])
