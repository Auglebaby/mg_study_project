from backend.business import *
from demo.fixtures.validate import validate_samples

def documents():
    return validate_samples(json.loads(Path(__file__).with_name('knowledge.json').read_bytes()))

def import_pack(c,actor,live=False):
    require(not live or LOCAL_DEMO,'正式环境必须人工发布',403)
    count=0
    for doc in documents():
        key='material:'+digest(js(doc))
        if fetch(c,9,ref=key):continue
        state='已发布' if live else '待审核'
        policy='政策' in doc['source']
        faq=doc['source'].endswith('问答')
        meta=dict(doc,until=day(30),policy=policy,faq=faq)
        rid=put(c,9,actor,state,meta,key)
        if faq:put(c,72,actor,state,dict(document=rid,version=1,title=doc['title'],scope=doc['scope']),rid)
        count+=1
    return {'message':f'新增 {count} 条资料','count':count}
