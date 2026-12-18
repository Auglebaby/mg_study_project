"""Self-service operations. The account always comes from the validated session."""
import re
import unicodedata

from backend import identity, sms
from backend.accounts import mask_email, valid_email, valid_password
from backend.business import ROLES
from backend.storage import firm_uid, audit, change, digest, fetch, field, mask, require, slow, uid


def clean_name(value):
    if not isinstance(value, str) or any(unicodedata.category(ch) in ('Cc','Cf','Zl','Zp','Cs') for ch in value):
        raise ValueError('称呼不能包含控制字符或换行')
    name=value.strip()
    if not 1<=len(name)<=30 or mask(name)!=name:
        raise ValueError('称呼限 1–30 字，请勿填写手机号或邮箱')
    return name


def version(x):
    return firm_uid('profile:'+x['rid']+':'+str(x['revision']))

def details(x):
    # Never return the account record wholesale, even to its owner.
    return dict(account=x['owner'],title=x['title'],role=ROLES[x['role']],
                team=x.get('team',''),teacher=x.get('teacher',''),
                phone=mask(x.get('phone') or ''),email=mask_email(x.get('email') or ''),
                version=version(x),mfa=bool(identity.factor(x)),avatar=x.get('avatar',''))


def update(c,u,r,op,d,sid,files=None):
    require(r!='guest','请先登录',403)
    x=fetch(c,2,ref=u,lock=True)
    identity.check_session(x,sid)
    require(isinstance(d.get('version'),str),'缺少资料版本')
    require(d['version']==version(x),'资料有更新，请重新打开个人中心',409)
    if op=='password_change':
        return change_password(c,u,x,d)
    if op in ('avatar_save','avatar_remove'):
        from backend.avatar import replace
        changes={'avatar':replace(x,op,d,files)}
    elif op=='phone_change':
        require(set(d)=={'version','phone','code'},'请核对手机号和验证码')
        phone=field(d,'phone',11)
        sms.verify(phone,'profile',field(d,'code',6),owner=identity.sms_owner(x))
        changes={'phone':mask(phone)}
    else:
        require(op=='profile_save' and set(d)<={'title','version','email'},'仅能修改称呼与邮箱')
        try:title=clean_name(d.get('title'))
        except ValueError as exc:require(False,str(exc))
        changes={'title':title}
        if 'email' in d:
            email=d['email']
            require(isinstance(email,str) and (email=='' or valid_email(email)),'请输入有效的邮箱地址')
            changes['email']=mask_email(email)
    change(c,2,x,d=changes)
    audit(c,u,op,x['rid'])
    return details(fetch(c,2,ref=u))


def change_password(c,u,x,d):
    from backend.server import pwdhash
    require(set(d)<={'version','current','password','confirm','otp'},'改密字段无效')
    slow('pwd-change:'+digest(u))
    old=field(d,'current',120)
    require(old==d['current'] and identity.password_matches(x,old),'当前密码不正确',401)
    password=d.get('password')
    require(valid_password(password) and not re.search(r'[\x00-\x1f\x7f]',password),
            '新密码须为 8–100 位，含英文字母和数字，首尾不能有空格')
    require(password==d.get('confirm'),'两次新密码输入不一致')
    require(password!=old,'请使用不同于当前密码的新密码')
    changes={'passwordVersion':x.get('passwordVersion',0)+1,'salt':uid()}
    secret=identity.factor(x)
    if secret:
        slow('otp:'+digest(u))
        changes['lastStep']=identity.verify_code(c,x,secret,d.get('otp'))
    changes['hash']=pwdhash(password,changes['salt'])
    change(c,2,x,d=changes)
    audit(c,u,'修改登录密码',x['rid'])
    return dict(relogin=True)
