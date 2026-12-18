"""Fail closed for the HTTPS entry point. Only names of missing settings leave this module."""
from urllib.parse import urlsplit
from pathlib import Path
import json,re

def check(get, *, demo=False, production=False):
    issues=[]
    def secure(value,local=False):
        try:
            a=urlsplit(value)
            port=a.port
            return bool(a.scheme=='https' and a.hostname and not a.username and not a.password and not a.fragment
                        and (local or ('.' in a.hostname and not re.search(r'(^127\.|^10\.|^192\.168\.|^172\.(1[6-9]|2\d|3[01])\.|\.localhost$|\.local$|\.test$|\.invalid$|\.example$)',a.hostname))))
        except (ValueError,TypeError):return False
    mode=get('ENV')
    if mode not in ('production','preproduction'):issues.append('ENV')
    if production and mode!='production':issues.append('production mode')
    if demo or get('RUNTIME') or get('WORLD_QA'):issues.append('simulation')
    if not re.fullmatch('[A-Z2-7]{32}',get('ADMIN_TOTP')):issues.append('ADMIN_TOTP')
    if get('HTTPS')!='1':issues.append('HTTPS')
    origin=get('PUBLIC_ORIGIN')
    if not secure(origin,mode=='preproduction') or origin!='https://'+urlsplit(origin).netloc:issues.append('PUBLIC_ORIGIN')
    for k in ['TLS_CERT','TLS_KEY']:
        if not get(k) or not Path(get(k)).is_file():issues.append(k)
    if get('DB_PORT')!=('3306' if get('CONTAINER')=='1' else '23965' if mode=='preproduction' else '23961'):issues.append('DB_PORT')
    keys=['DB_KEY','STORE_KEY','CACHE_KEY','VECTOR_KEY','SIGN','ADMIN_PASS']
    for k in keys:
        if len(get(k))<24:issues.append(k)
    if len(set(get(k) for k in keys))!=len(keys):issues.append('independent secrets')
    if mode=='production' or production:
        for k in ('CRM','SIS','NOTIFY','POLICY','ASR','TTS','OCR','ERP','OA'):
            if not secure(get(k)) or not get(k+'_TOKEN'):issues.append(k)
        try:models=json.loads(get('MODELS'))
        except (TypeError,ValueError):models={}
        if not isinstance(models,dict):models={}
        available=set()
        for name in ('GPT-6.3 Astra','GPT-6.2','deepseek-V4.1-flash','Qwen3.7-max'):
            spec=models.get(name)
            if (isinstance(spec,dict) and all(isinstance(spec.get(k),str) and spec[k].strip() for k in ('url','token','id'))
                    and secure(spec['url']) and get(spec['token'])):
                available.add(spec['id'])
        if len(available)<2:issues.append('MODELS (generator + independent review)')
        if not re.fullmatch('[a-f0-9]{64}',get('EVAL_APPROVED')):issues.append('EVAL_APPROVED')
        if not get('EVAL_LIMITS'):issues.append('EVAL_LIMITS')
        if get('CONTENT_APPROVED')!='1':issues.append('CONTENT_APPROVED')
    return issues

def require_ready(get,demo):
    problems=check(get,demo=demo)
    if problems:raise RuntimeError('配置尚未满足启动要求 · '+', '.join(problems))
