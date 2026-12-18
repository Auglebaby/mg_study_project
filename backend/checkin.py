"""Private student check-ins. Do not persist conversation text or contact details."""
from backend.business import *
WINDOW=dt.timedelta(hours=168)
MESSAGE='最近学习和生活还顺利吗？如果有想聊的事，我在这里。需要老师帮助时，也可以告诉我。'

def due(last,clock,sent,enabled):
    return enabled and not sent and last is not None and clock-last>=WINDOW

def profile(c,user,lock=False):
    return fetch(c,10,ref='checkin:'+user,lock=lock)

def status(c,user):
    x=profile(c,user) or {}
    return dict(enabled=x.get('enabled',True),contacted=bool(x.get('last')),sent=x.get('sent',False))

def remember(c,u,clock):
    x=profile(c,u,True)
    data=dict(last=clock.isoformat(),sent=False)
    if x:change(c,10,x,'计时' if x['enabled'] else '关闭',data)
    else:put(c,10,u,'计时',dict(data,enabled=True),'checkin:'+u)

def send(c,x,clock):
    if not x or not x.get('last') or not due(dt.datetime.fromisoformat(x['last']),clock,x['sent'],x['enabled']):return False
    who=fetch(c,2,ref=x['owner'])
    if not who or who['role']!='student' or who['state']!='启用':return False
    put(c,31,x['owner'],'未读',dict(title=MESSAGE,topic='assistant-checkin'),'remind7:'+x['rid']+':'+str(x['revision']))
    change(c,10,x,'已提醒',dict(sent=True))
    return True

def sweep(c,clock):
    c.execute(f"""SELECT owner FROM {tbl(10)} WHERE state='计时' AND
        JSON_UNQUOTE(JSON_EXTRACT(data,'$.last'))<=%s ORDER BY updated""",((clock-WINDOW).isoformat(),))
    return sum(send(c,profile(c,x['owner'],True),clock) for x in c.fetchall())

def overview(c,r,u):
    """Teacher-facing care overview: only linked students, no raw chat text."""
    allowed(r,BOSS|{'care'})
    clock=now();profiles={x['owner']:x for x in rows(c,10,limit=None) if x['state']!='已归档'}
    items=[]
    for x in rows(c,2,state='启用',limit=None):
        if x.get('role')!='student' or (r not in BOSS and x.get('teacher','care')!=u):continue
        who=x['owner'];p=profiles.get(who,{});last=p.get('last');days=None
        if last:
            days=max(0,(clock-dt.datetime.fromisoformat(last)).days)
        mood=rows(c,19,who,limit=1)
        m=mood[0] if mood else {}
        items.append(dict(student=who,title=x.get('title',''),teacher=x.get('teacher',''),
                          last=last or '',days=days,enabled=p.get('enabled',True),sent=p.get('sent',False),
                          overdue=bool(due(dt.datetime.fromisoformat(last),clock,p.get('sent',False),p.get('enabled',True)) if last else False),
                          mood=m.get('tag',''),score=m.get('score'),moodAt=str(m.get('created',''))[:16]))
    return items

def manage(c,u,r,op,d):
    allowed(r,{'student'})
    x=profile(c,u,True)
    if op=='checkin_preview':
        require(LOCAL_DEMO,'仅限本机演示',403)
        require(x and x.get('last') and x['enabled'] and not x['sent'],'请先开启关怀并与助手交谈一次',409)
        require(send(c,x,dt.datetime.fromisoformat(x['last'])+WINDOW),'未触发',409)
        return dict(message='已模拟满七天，提醒已送至站内和微信助手')
    enabled=d.get('enabled')
    require(type(enabled)==bool,'请选择是否开启关怀')
    if x:
        state=('已提醒' if x['sent'] else '计时') if enabled and x.get('last') else '待联系' if enabled else '关闭'
        change(c,10,x,state,dict(enabled=enabled))
    else:put(c,10,u,'待联系' if enabled else '关闭',dict(enabled=enabled,sent=False),'checkin:'+u)
