"""Constrained SQL generation for four business entities plus read-only lookups."""
from backend.business import *
def filters(c,i,role,user,text):
    where=[];args=[]
    if i in (16,21) and role in CARE:
        found=[x['owner'] for x in rows(c,2,state='启用',limit=None)
               if x.get('role')=='student' and (x['owner'] in text or x.get('title','') in text)]
        if len(found)==1:where.append('owner=%s');args.extend(found)
        elif len(found)>1 or re.search('查一下.+的|查.{2,8}同学|查.{1,12}的(?:成绩|投诉)',text):
            where.append('1=0')
    if i==23 and role in BOSS:
        found=[x['owner'] for x in rows(c,2,state='启用',limit=None)
               if x.get('role') in EMP and (x['owner'] in text or x.get('title','') in text)]
        if len(found)==1:where.append('owner=%s');args.extend(found)
        elif len(found)>1 or re.search('查一下.+的',text):where.append('1=0')
    if i==16:
        subject=next((k for k in ('数学','英语','语文','德语','物理','化学','口语','听力') if k in text),None)
        if subject:
            where.append("JSON_UNQUOTE(JSON_EXTRACT(data,'$.title')) LIKE %s")
            args.append('%'+subject+'%')
    if i==21:
        st=next((k for k in ('待处理','处理中','待评价','已结案','重新打开') if k in text),None)
        if st:where.append('state=%s');args.append(st)
    if '昨天' in text:
        where+=['created >= %s','created < %s'];args+=[day(-1),day()]
    if '本月' in text:where.append('created >= %s');args.append(day()[:8]+'01')
    return where,args
