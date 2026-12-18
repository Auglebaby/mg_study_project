from backend.dialogue import retrieve, BLOCK
from backend.business import allowed, field, require, when, day, decode, extract, fetch, put, mask, digest, js, env
from backend.knowledge import clean
import re

def handle(c,user,role,op,data):
    allowed(role,{'admin'})
    if op=='knowledge_search':
        scope=field(data,'scope',12)
        require(scope in ['公共','学员','员工'],'请选择模拟身份')
        hits=retrieve(c,field(data,'text',250),{'公共':'guest','学员':'student','员工':'staff'}[scope])
        return {'items':[dict(title=x['title'],detail=mask(x['detail']),source=x.get('source',''),scope=x['scope']) for x in hits]}
    name=field(data,'name',160)
    ext=name.rsplit('.',1)[-1].lower()
    require(ext in ('md','txt','pdf','docx','xlsx','csv','tsv'),'请使用文本、PDF、DOCX 或表格')
    scope=field(data,'scope',12)
    require(scope in ['公共','学员','员工'],'请选择可见范围')
    until=when(data,'until')
    require(until>=day(),'复核日期不能早于今天')
    title=mask(field(data,'title',80))
    raw=decode(field(data,'base64',8388608))
    require(0<len(raw)<=6291456,'请上传 6 MB 以内的非空文件')
    fragments=extract(ext,raw)
    banned=[x.strip() for x in env('BLOCKLIST').split('|') if x.strip()]
    added=skipped=0
    for pos,text in fragments:
        text=clean(text)
        for offset in range(0,len(text),550):
            require(added+skipped<200,'单次最多处理 200 个片段，请拆分后导入')
            body=text[offset:offset+610].strip()
            source=mask(name)+' · '+mask(pos)+' · '+str(offset//550+1)
            combined=title+' '+body+' '+source
            if len(body)<5 or re.search(BLOCK,combined,re.I) or any(x in combined for x in banned):
                skipped+=1
                continue
            key=digest(js([scope,title,source,body,until]))
            if fetch(c,9,ref=key):
                skipped+=1
                continue
            put(c,9,user,'待审核',dict(title=title,scope=scope,detail=body,source=source,until=until),key)
            added+=1
    return {'added':added,'skipped':skipped,'message':f'新增 {added} 条待审核资料，跳过 {skipped} 条重复或不适用片段'}
