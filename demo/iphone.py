"""Short-lived, single-device HTTPS listener. The business app stays loopback-only."""
import base64
import datetime as dt
import ipaddress
import json
import secrets
import socket
import tempfile
import threading
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
import uvicorn

from backend import identity, manual_sms, sms
from backend.storage import (ROOT, LOCAL_DEMO, audit, cache, field, fetch, firm_uid, mask,
                             require, slow, transaction)

PORT=18787
LIFETIME=1800
_NETWORKS=tuple(map(ipaddress.ip_network,('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')))
_current=None
_guard=threading.Lock()


def private_address(value):
    try:
        ip=ipaddress.IPv4Address(value)
        if any(ip in network for network in _NETWORKS):return str(ip)
    except ValueError:
        pass
    raise HTTPException(422,'请选择可信 Wi-Fi 的私有 IPv4 地址')


def addresses():
    try:
        items=socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET)
    except OSError:
        return []
    return sorted({x[4][0] for x in items if any(ipaddress.ip_address(x[4][0]) in n for n in _NETWORKS)})


def configure_tls(config,address,folder):
    """Keep the CA signing key in memory only. Discard leaf files after TLS context load."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes,serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID,ExtendedKeyUsageOID
    ca_key=ec.generate_private_key(ec.SECP256R1())
    leaf_key=ec.generate_private_key(ec.SECP256R1())
    now=dt.datetime.now(dt.timezone.utc)
    def name(s):return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,s)])
    issuer=name('Meixue Test '+secrets.token_hex(4))
    def builder(subject,key,is_ca):
        return (x509.CertificateBuilder().subject_name(subject).issuer_name(issuer)
                .public_key(key.public_key()).serial_number(x509.random_serial_number())
                .not_valid_before(now-dt.timedelta(minutes=3)).not_valid_after(now+dt.timedelta(minutes=40))
                .add_extension(x509.BasicConstraints(ca=is_ca,path_length=0 if is_ca else None),critical=True)
                .add_extension(x509.KeyUsage(digital_signature=not is_ca,content_commitment=False,
                    key_encipherment=False,data_encipherment=False,key_agreement=False,key_cert_sign=is_ca,
                    crl_sign=is_ca,encipher_only=False,decipher_only=False),critical=True)
                .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()),critical=False)
                .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()),critical=False))
    ca=builder(issuer,ca_key,True).sign(ca_key,hashes.SHA256())
    leaf=(builder(name(address),leaf_key,False)
          .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(address))]),critical=False)
          .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]),critical=False)
          .sign(ca_key,hashes.SHA256()))
    cert=folder/'server.pem'
    key=folder/'server.key'
    cert.write_bytes(leaf.public_bytes(serialization.Encoding.PEM))
    key.write_bytes(leaf_key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,
                                           serialization.NoEncryption()))
    config.ssl_keyfile=str(key)
    config.ssl_certfile=str(cert)
    config.load()
    return dict(certificate=base64.b64encode(ca.public_bytes(serialization.Encoding.DER)).decode('ascii'),
                fingerprint=ca.fingerprint(hashes.SHA256()).hex(':').upper())


def endpoint(pair):
    api=FastAPI(openapi_url=None,docs_url=None,redoc_url=None,redirect_slashes=False)

    @api.post('/task')
    def task(request:Request):
        # No request body or query string. Only fixed actions in headers are accepted.
        h=request.headers
        def reply(status,message,code=200,**extra):
            return JSONResponse(dict(status=status,message=message,**extra),status_code=code,
                                headers={'Cache-Control':'no-store','Referrer-Policy':'no-referrer'})
        if (request.url.scheme!='https' or not request.client or request.client.host!=pair.peer
                or h.get('host')!=pair.host or request.url.query or h.get('origin')
                or not secrets.compare_digest(h.get('x-mx-pair','').encode(),pair.token.encode())):
            return reply('denied','配对信息不匹配',403)
        action=h.get('x-mx-action','')
        rid=h.get('x-mx-id','')
        if action not in ('next','sent','cancel') or (action!='next' and not rid):
            return reply('invalid','操作无效',422)
        try:
            with transaction() as c:
                with pair.lock:
                    if not pair.active():return reply('closed','请在电脑重新配对',410)
                    if identity.validate(c,pair.user,pair.sid)!='admin':
                        return reply('closed','管理员会话失效',403)
                    data=manual_sms.shortcut(c,pair.user,pair.tag,pair.recipient,action,rid)
            return reply(**data)
        except HTTPException as exc:
            if exc.status_code==401:pair.stop()
            return reply('expired','会话或任务已失效，请返回电脑核对。请勿重复发送。',exc.status_code)
        except Exception:
            return reply('error','请在电脑核对任务状态，请勿重复发送。',503)
    return api


class Pair:
    def __init__(self,user,sid,address,peer,recipient):
        self.user=user
        self.sid=sid
        self.tag=secrets.token_hex(12)
        self.peer=peer
        self.recipient=firm_uid('recipient:'+recipient)
        self.label=mask(recipient)
        self.host=f'{address}:{PORT}'
        self.url=f'https://{self.host}/task'
        self.token=secrets.token_urlsafe(24)
        self.end=time.monotonic()+LIFETIME
        self.lock=threading.RLock()
        self.closed=threading.Event()
        config=uvicorn.Config(endpoint(self),host=address,port=PORT,access_log=False,
                              log_config=None,log_level='critical',proxy_headers=False,server_header=False,
                              ws='none',lifespan='off',timeout_keep_alive=3,timeout_graceful_shutdown=2,
                              limit_concurrency=12)
        private=ROOT/'local/private'
        private.mkdir(exist_ok=True,parents=True)
        with tempfile.TemporaryDirectory(dir=private,prefix='tls-') as folder:
            self.cert=configure_tls(config,address,Path(folder))
        self.server=uvicorn.Server(config)
        self.thread=threading.Thread(target=self.server.run,daemon=True,name='iphone-https')

    def active(self):
        return (not self.closed.is_set() and time.monotonic()<self.end
                and cache.get('auth:'+self.sid)==self.user and self.thread.is_alive())

    def stop(self):
        with self.lock:
            self.closed.set()
            self.server.should_exit=True
            manual_sms.disconnect(self.tag)

    def watch(self):
        while not self.closed.wait(1):
            if not self.active():
                self.stop()
                return

    def start(self):
        self.thread.start()
        for _ in range(100):
            if not self.thread.is_alive():break
            if self.server.started:
                threading.Thread(target=self.watch,daemon=True,name='iphone-timeout').start()
                return
            time.sleep(.03)
        self.stop()
        raise HTTPException(503,'无法启动临时 HTTPS，请检查所选地址和 18787 端口')


def status():
    pair=_current
    if pair and pair.active():
        return dict(enabled=True,url=pair.url,recipient=pair.label,
                    remaining=max(0,int(pair.end-time.monotonic())),**pair.cert)
    return dict(enabled=False)


def shutdown():
    global _current
    with _guard:
        if _current:_current.stop()
        _current=None


def manage(c,u,r,sid,op,d):
    global _current
    require(LOCAL_DEMO and manual_sms.line() and r=='admin','仅本机管理员可操作',403)
    if op=='shortcut_config':return dict(addresses=addresses())
    if op=='shortcut_stop':
        shutdown()
        audit(c,u,op,'iphone')
        return dict(message='已关闭快捷指令中转，请移除 iPhone 测试证书。')
    require(op=='shortcut_start' and d.get('consent') is True,'请确认仅在可信 Wi-Fi 联调')
    slow('pair:'+sid)
    member=fetch(c,2,ref=u,lock=True)
    identity.check_session(member,sid)
    require(identity.password_matches(member,field(d,'current',120)),'管理员密码不正确',401)
    address=private_address(field(d,'address',15))
    peer=private_address(field(d,'peer',15))
    require(address in addresses() and peer!=address,'请核对电脑和手机的 Wi-Fi 地址')
    phone=field(d,'phone',11)
    require(sms.PHONE.fullmatch(phone),'请填写授权接收测试短信的手机号')
    with _guard:
        require(not (_current and _current.active()),'已有配对，请先关闭',409)
        if _current:_current.stop()
        try:
            pair=Pair(u,sid,address,peer,phone)
            pair.start()
        except (OSError,ValueError):
            raise HTTPException(503,'临时 HTTPS 启动失败，请核对本机环境')
        _current=pair
        try:
            audit(c,u,op,pair.tag)
            import io,qrcode
            output=io.BytesIO()
            qrcode.make(pair.token,box_size=5,border=4).save(output,format='PNG')
            return dict(**status(),pairing=pair.token,qr=base64.b64encode(output.getvalue()).decode())
        except Exception:
            pair.stop()
            raise
