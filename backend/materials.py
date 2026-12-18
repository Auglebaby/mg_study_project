from backend.business import *

def refresh(c,actor):
    data=remote('POLICY',{'op':'changes','date':day()})
    require(isinstance(data,dict) and isinstance(data.get('items'),list) and len(data['items'])<=100,'政策返回格式无效')
    count=0
    for raw in data['items']:
        require(isinstance(raw,dict),'政策格式错误')
        item={k:mask(field(raw,k,n)) for k,n in [('source',128),('title',120),('detail',2500),('version',64)]}
        item.update(until=when(raw,'until'),scope='公共',policy=True)
        require(item['until']>=day(),'资料已失效')
        k='policy:'+digest(js([item['source'],item['version'],item['title']]))
        if fetch(c,9,ref=k):continue
        put(c,9,actor,'待审核',item,k)
        count+=1
    if count:notify(c,'admin',f'新增 {count} 条政策待审核','policy')
    return {'message':f'同步 {count} 条待审政策','count':count}

def refresh_job():
    if env('POLICY'):
        with transaction() as c:refresh(c,'admin')
