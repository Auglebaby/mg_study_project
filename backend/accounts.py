"""Self-service signup creates no privileges. Only an administrator can grant a role."""
import re
from backend.business import ROLES,EMP
from backend.storage import (require,fetch,change,field,rows,put,notify,audit,uid,env,slow,digest,mask)

ASSIGNABLE=('student','care','parent','school','staff','finance','manager')

def validate_name(name):
    if (not isinstance(name,str) or not re.fullmatch('[a-z][a-z0-9_]{2,27}',name)
            or name in ROLES or name in ('system','anonymous','pending','root')):
        raise ValueError('账号须为 3–28 位，以小写字母开头，仅含小写字母、数字、下划线，且不能使用保留名称')
    return name

def valid_password(password):
    return (isinstance(password,str) and 8<=len(password)<=100 and password==password.strip()
            and bool(re.search('[A-Za-z]',password)) and bool(re.search('[0-9]',password)))

def valid_email(email):
    return bool(len(email)<=100 and re.fullmatch(r'[A-Za-z0-9_%+\-]+(?:\.[A-Za-z0-9_%+\-]+)*@(?:[A-Za-z0-9](?:[A-Za-z0-9\-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,}',email))

def mask_email(email):
    if not email or '@' not in email:return ''
    name,domain=email.split('@',1)
    return name[:1]+'***@'+domain

def register(c,u,d):
    from backend.server import pwdhash
    from backend import sms
    require(u.startswith('visitor-'),'请先退出当前账号',403)
    require(set(d)<={'name','password','title','phone','code','email'},'注册仅支持账号、密码、称呼、手机号、验证码与邮箱')
    require({'name','password','title','phone','code'}<=set(d),'请填写手机号并完成短信验证')
    try:name=validate_name(d.get('name'))
    except ValueError as exc:require(False,str(exc))
    title=field(d,'title',30)
    phone=str(d.get('phone') or '').strip()
    require(re.fullmatch(sms.PHONE,phone),'请输入有效的 11 位手机号')
    email=str(d.get('email') or '').strip()
    if email:
        require(valid_email(email),'请输入有效的邮箱地址')
    password=field(d,'password',100)
    require(password==d['password'] and valid_password(password),'密码须为 8–100 位，且同时包含字母和数字，首尾无空格')
    require(not fetch(c,2,ref=name),'账号不可用，请更换账号或联系管理员',409)
    sms.verify(phone,'register',field(d,'code',8))
    salt=uid()
    member=dict(role='pending',title=title,team='',special='',contact='站内联系',teacher='',
                phone=mask(phone),email=mask_email(email) if email else '',
                salt=salt,hash=pwdhash(password,salt),epoch=0)
    record=put(c,2,name,'待审核',member,name)
    audit(c,u,'注册申请',record)
    notify(c,'admin','有新账号待审核，请在系统管理中分配身份。','admin')
    return {'message':'申请已提交。管理员分配身份后，即可使用账号密码登录。'}

def roster(c):
    pending=[];members=[];teachers=[]
    for x in rows(c,2,limit=None):
        who=x['owner']
        row=dict(id=x['rid'],name=who,title=x['title'],role=x['role'],version=x['revision'],
                 teacher=x.get('teacher',''),team=x.get('team',''),state=x['state'],
                 phone=x.get('phone',''),email=x.get('email',''))
        if x['state']=='待审核':pending.append(row)
        if x['state']=='启用':
            if x['role']=='care' and not (env('ENV') in ('production','preproduction') and who=='care'):
                teachers.append(dict(name=who,title=x['title']))
            if who not in ROLES and x['role']!='admin':members.append(row)
    return dict(signups=pending,members=members,teachers=teachers,roles={k:ROLES[k] for k in ASSIGNABLE})

def decide(c,u,r,d):
    require(r=='admin','仅管理员可分配身份',403)
    require(set(d)<={'id','version','status','role','team','teacher'},'身份字段错误')
    member=fetch(c,2,rid=field(d,'id',24),lock=True)
    require(member,'申请不存在',404)
    target=member['owner']
    require(target not in ROLES and target!=u and member['role']!='admin','受保护账号不可修改',403)
    require(str(member['revision'])==str(d.get('version')),'记录已更新，请刷新后再试',409)
    decision=field(d,'status',8)
    if decision=='驳回':
        require(member['state']=='待审核','申请已处理',409)
        change(c,2,member,'已驳回',dict(hash='',salt='',epoch=member.get('epoch',0)+1))
        audit(c,u,'驳回注册',member['rid'])
        return {'message':'已驳回注册申请'}
    expected={'批准':'待审核','变更':'启用'}
    require(decision in expected and member['state']==expected[decision],'申请状态已变化',409)
    role=field(d,'role',16)
    require(role in ASSIGNABLE,'不能分配此身份',403)
    if member['role']=='care' and role!='care':
        require(not any(x.get('teacher')==target for x in rows(c,2,state='启用',limit=None)),'请先移交名下学员',409)
    teacher=''
    if role=='student':
        teacher=field(d,'teacher',28)
        mentor=fetch(c,2,ref=teacher,lock=True)
        require(mentor and target!=teacher and mentor['state']=='启用' and mentor['role']=='care','请选择有效的辅导老师')
        require(env('ENV') not in ('production','preproduction') or teacher!='care','请指定实名辅导老师')
    if member['role']=='student' and teacher!=member.get('teacher',''):
        require(not rows(c,17,target,'待审批',limit=1),'请先办结该学员的待审批请假',409)
        require(not any(x['state'] in ('待处理','处理中','重新打开') for x in rows(c,21,target,limit=None)),
                '请先办结该学员的反馈',409)
    team=field(d,'team',40) if d.get('team') and role in EMP else ROLES[role]
    require(decision=='批准' or (role,teacher,team)!=(member['role'],member.get('teacher',''),member.get('team','')),'请选择新的身份或归属',409)
    change(c,2,member,'启用',dict(role=role,team=team,teacher=teacher,special=ROLES[role],epoch=member.get('epoch',0)+1))
    for grant in rows(c,34,target,'有效',limit=None):
        if grant.get('scope') in ('部门','项目'):change(c,34,grant,'撤销')
    audit(c,u,'分配身份 · '+ROLES[role],member['rid'])
    notify(c,target,'账号已开通，当前身份为'+ROLES[role]+'。' if decision=='批准' else '你的身份已更新为'+ROLES[role]+'。','security')
    return {'message':'身份已生效，旧会话已失效。'}
