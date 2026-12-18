"""Run with the same credentials as the application. Does not contact external services."""
from backend.business import *
def due_reminders():
    with transaction() as c:
        instant=now().strftime('%Y-%m-%d %H:%M')
        c.execute(f"""SELECT * FROM {tbl(25)} WHERE state=%s AND
            JSON_EXTRACT(data,'$.personal') IS NOT NULL AND
            JSON_UNQUOTE(JSON_EXTRACT(data,'$.due'))<=%s FOR UPDATE""",('待办',day()))
        for x in map(record,c.fetchall()):
            if x['due']+' '+x['time']>instant:continue
            ensure(c,31,'personal:'+x['rid'],x['owner'],'未读',
                   dict(title='提醒 · '+x['title'],topic='inbox'))
            change(c,25,x,'已提醒')

def run():
    with transaction() as c:
        for x in rows(c,17,state='待审批',limit=None):
            if (now()-x['created']).total_seconds()>=86400:
                ensure(c,31,'late:'+x['rid'],x.get('teacher','care'),'未读',dict(title='请假超过 24 小时待审批',topic=x['rid']))
        for x in rows(c,21,limit=None):
            if x['state'] in ['待处理','处理中','重新打开'] and (now()-x['created']).total_seconds()>172800:
                key='late:'+x['rid']
                if not fetch(c,25,ref=key):
                    put(c,25,recipient(c,'manager'),'待办',dict(title='反馈超过 48 小时未解决',target=x['rid'],due=day()),key)
                    notify(c,recipient(c,'manager'),'请跟进超时反馈',x['rid'])
        for x in rows(c,25,state='待办',limit=None):
            if x.get('personal') or (x.get('custom') and not x.get('target')):continue
            if x.get('due') and day()<=x['due']<=day(0 if x.get('custom') else 1):
                ensure(c,31,('remind:'+x['target']+day()) if x.get('custom') else 'due:'+day()+x['rid'],x['owner'],'未读',dict(title='近期待办 · '+x['title'],topic=x['rid']))
        for x in rows(c,73,limit=None):
            if x.get('expires','9999')<=day() and x['state']!='原件已清理':
                for a in rows(c,74,x['owner'],limit=None):
                    if a.get('batch')==x['rid'] and a.get('raw'):
                        change(c,74,a,d={'raw':''})
                blobs.remove_object(bucket,x['object'])
                change(c,73,x,'原件已清理',{'object':''})
                audit(c,'system','到期清理原件',x['rid'])
if __name__=='__main__':run()
