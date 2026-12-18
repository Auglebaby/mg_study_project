"""Short-lived SMS verification codes. Only one-way hashes are stored."""
import json, re, secrets, time
from fastapi import HTTPException
from backend.storage import cache, digest, env, require, mask, audit, now, LOCAL_DEMO, firm_uid

PHONE = re.compile(r'1[3-9][0-9]{9}')
PURPOSES = {'register': '注册', 'contact': '预约回访', 'profile': '更换手机号'}
TTL = 300
MAX_TRIES = 5


def _code_key(phone, purpose, owner=''):
    return 'sms:code:' + firm_uid(phone + ':' + purpose + (':' + owner if owner else ''))


def _provider():
    return env('SMS') or env('SMS_URL')


def send(c, u, d, *, owner=''):
    phone = str(d.get('phone') or '').strip()
    purpose = str(d.get('purpose') or 'register')
    require(re.fullmatch(PHONE, phone), '请输入有效的 11 位手机号')
    require(purpose in PURPOSES, '验证码用途无效')
    from backend import manual_sms
    provider = _provider()
    if not provider:
        require(LOCAL_DEMO, '短信服务尚未配置，请联系管理员', 503)
    cool = 'sms:cool:' + firm_uid(phone + ':' + purpose)
    require((u.startswith('visitor-') and purpose=='register' and not owner)
            or (not u.startswith('visitor-') and purpose=='profile' and owner),'验证码用途不匹配',403)
    if not cache.set(cool,1,nx=True,ex=60):
        raise HTTPException(429, '验证码发送过于频繁，请 60 秒后再试')
    day_key = 'sms:day:' + firm_uid(phone) + ':' + now().strftime('%Y%m%d')
    count = cache.incr(day_key)
    if count == 1:
        cache.expire(day_key, 86400)
    if count > 10:
        raise HTTPException(429, '今日验证码发送次数已达上限，请明天再试')
    code = ''.join(str(secrets.randbelow(10)) for _ in range(6))
    result = {'message': '验证码已发送，5 分钟内有效。', 'expires': TTL}
    if manual_sms.line():
        manual_sms.enqueue(phone,code,purpose,owner)
        cache.delete(_code_key(phone,purpose,owner))
        audit(c,u,'申请人工短信',mask(phone))
        return dict(message='已排队，等待管理员用手机发送。验证码在确认发送后 5 分钟内有效。',queued=True)
    if provider:
        from backend.storage import request_json
        try:
            response = request_json(provider, {'phone': phone, 'code': code, 'purpose': purpose, 'expires': TTL},
                                    env('SMS_TOKEN') or env('SMS_KEY'), timeout=8)
            require(isinstance(response, dict) and response.get('accepted') is True, '短信发送失败，请稍后重试', 503)
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(503, '短信发送失败，请稍后重试')
    else:
        result['demo'] = True
        result['code'] = code
        result['message'] = '本机演示：验证码已生成并自动填入，仅用于本机验证。'
    record = {'h': firm_uid(phone + ':' + purpose + ':' + code), 'exp': time.time() + TTL, 'tries': 0}
    cache.setex(_code_key(phone, purpose, owner), TTL, json.dumps(record))

    audit(c, u, '发送短信验证码', mask(phone))
    return result


def verify(phone, purpose, code, *, owner=''):
    phone = str(phone or '').strip()
    code = str(code or '').strip()
    require(re.fullmatch(PHONE, phone), '请输入有效的 11 位手机号')
    require(purpose in PURPOSES, '验证码用途无效')
    require(re.fullmatch(r'[0-9]{6}', code), '请输入 6 位短信验证码')
    key = _code_key(phone, purpose, owner)
    raw = cache.get(key)
    if not raw:
        raise HTTPException(422, '验证码已失效，请重新获取')
    try:
        record = json.loads(raw)
    except ValueError:
        cache.delete(key)
        raise HTTPException(422, '验证码已失效，请重新获取')
    if time.time() >= float(record.get('exp', 0)):
        cache.delete(key)
        raise HTTPException(422, '验证码已过期，请重新获取')
    attempts='sms:attempts:'+record['h']
    count=cache.incr(attempts)
    if count==1:cache.expire(attempts,TTL)
    require(count<=MAX_TRIES,'验证码尝试次数过多，请重新获取',429)
    require(secrets.compare_digest(record['h'],firm_uid(phone+':'+purpose+':'+code)), '验证码不正确',422)
    # Only one verifier may consume a given challenge.
    require(cache.delete(key)==1,'验证码已失效，请重新获取',422)
    return True
