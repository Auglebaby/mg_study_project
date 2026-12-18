"""Runs only against disposable demo or QA stack through verify.client."""
from tests.integration import verify
import unittest
from backend.business import *
from backend.pipeline65 import metrics
from unittest.mock import patch
from backend import identity
from backend import dispatch
import time
class Formula(unittest.TestCase):
    def test_rounding(self):
        self.assertEqual(metrics(15,6,4,1000,[1,2,3,4]),dict(open=5,cac_cents=167,median_days=2.5,expected_wins=3))
        self.assertEqual(metrics(25,5,15,100,[])['expected_wins'],1.3)
        self.assertIsNone(metrics(4,2,1,None,[])['cac_cents'])
        self.assertEqual(metrics(4,2,1,0,[])['cac_cents'],0)
        self.assertEqual(metrics(0,0,0,0,[]),dict(open=0,cac_cents=None,median_days=None,expected_wins=None))
        for args in [(1,1,1,1,[]),(1,0,0,1,[1]),(True,0,0,1,[]),(1,0,0,-1,[]),(1,1,0,1,[-1])]:
            with self.assertRaises(ValueError):metrics(*args)
    def test_known_otp(self):
        self.assertEqual(identity.otp(base64.b32encode(b'12345678901234567890').decode(),1),'287082')

class Features(unittest.TestCase):
    def test_catalogue(self):
        a=verify.client('admin');s=verify.client('student');p=verify.client('parent');t=verify.client('care');staff=verify.client('staff')
        offer=dict(country='德国',school='示例学院',major='音乐',term='2027 秋',until=day(2),currency='EUR',fees='学费：350.50，杂费：0',source='演练手册',materials='成绩单',backgrounds='高中毕业')
        staff('offer_create',dict(offer,until=day(-1)),422)
        staff('offer_create',dict(offer,fees='学费：-2'),422)
        key=staff('offer_create',offer)['id']
        staff('offer_create',offer,409)
        self.assertFalse(any(x['rid']==key for x in p('offers')['offers']))
        a('offer_review',dict(id=key,status='上架'))
        batch=s('intake',dict(text='高中毕业，德国音乐',offer=key,consent=True))
        self.assertEqual(batch['items'][0]['plans'][0]['score'],100)
        s('intake',dict(text='日本',offer=key,consent=True),422)
        rid=s('apply_start',dict(id=key))['id']
        s('apply_start',dict(id=key),409)
        step=dict(id=rid,revision=1,status='材料审核',detail='核对完成')
        s('apply_progress',step,422)
        upload=dict(id=rid,revision=1,index=0,name='test.pdf',base64=verify.encoded(b'bad'))
        s('apply_upload',upload,422)
        upload['base64']=verify.encoded(verify.pdf())
        file=s('apply_upload',upload)['id']
        s('apply_upload',upload,409)
        s('apply_upload',dict(upload,revision=2),409)
        s('apply_upload',dict(upload,revision=2,name='a.txt',base64=verify.encoded(b'updated')))
        download=dict(id=rid,fileId=file)
        self.assertEqual(t('apply_download',download)['base64'],upload['base64'])
        p('apply_download',download,403)
        share=dict(id=rid,parent='parent',until=day(1),consent=True)
        s('apply_share',dict(share,consent=False),422)
        g=s('apply_share',share)['id']
        self.assertEqual(set(p('applications')['items'][0]),{'state','title','date','until'})
        s('apply_revoke',dict(id=rid,grant=g));self.assertFalse(p('applications')['items'])
        s('apply_progress',dict(step,revision=3))
        t('apply_progress',dict(step,revision=4,status='已完成'),409)
        for rev,status in enumerate(('材料准备','材料审核','已递交','已录取','签证办理','已完成'),4):
            (s if rev==5 else t)('apply_progress',dict(step,revision=rev,status=status))
        self.assertEqual(s('applications')['items'][0]['state'],'已完成')
        nextid=a('offer_create',dict(offer,fees='学费：500'))['id']
        a('offer_review',dict(id=nextid,status='上架'),403)
        verify.client('manager')('offer_review',dict(id=nextid,status='上架'))
        s('apply_start',dict(id=key),409)
        self.assertEqual(s('applications')['items'][0]['offer']['fees'][0]['amount'],'350.50')
        s('prospect',dict(id=batch['items'][0]['rid'],consent=True,confirm=True),409)
        a('offer_review',dict(id=nextid,status='下架'))
    def test_checkin(self):
        from backend import checkin
        start=now();clock=start+dt.timedelta(days=7)
        self.assertTrue(checkin.due(start,clock,False,True))
        self.assertFalse(checkin.due(start,clock-dt.timedelta(microseconds=1),False,True))
        self.assertFalse(checkin.due(start,clock,True,True))
        self.assertFalse(checkin.due(start,clock,False,False))
        self.assertFalse(checkin.due(None,clock,False,True))
        self.assertFalse(checkin.due(clock,start,False,True))
        user=verify.client('student')
        for who in [None,'parent','staff']:verify.client(who)('checkin_toggle',dict(enabled=True),403)
        user('checkin_toggle',dict(enabled='false'),422)
        user('checkin_toggle',dict(enabled=False))
        user('chat',dict(text='想了解学业进度'))
        with transaction() as c:
            checkin.remember(c,'student',start)
            self.assertFalse(checkin.sweep(c,clock))
        user('checkin_toggle',dict(enabled=True))
        with transaction() as c:
            self.assertFalse(checkin.sweep(c,clock-dt.timedelta(seconds=1)))
            self.assertEqual(checkin.sweep(c,clock),1)
            self.assertFalse(checkin.sweep(c,clock+dt.timedelta(days=10)))
        self.assertTrue(user('base')['checkin']['sent'])
        user('chat',dict(text='你好'))
        self.assertFalse(user('base')['checkin']['sent'])
        if LOCAL_DEMO:
            user('checkin_preview',{})
            user('checkin_preview',{},409)
            self.assertEqual(len([x for x in user('base')['notices'] if x.get('topic')=='assistant-checkin']),2)
        else:user('checkin_preview',{},403)
    def test_access(self):
        a=verify.client('admin');m=verify.client('manager');x=verify.client()
        name='demo_'+uid()[:10];auth=dict(name=name,password=uid())
        a('account',dict(auth,role='staff',team='教室',special='升学',title='测试'))
        x('login',auth)
        project=verify.client('student')('order',dict(group='国际教育',title='授权测试'))['id']
        def ask(kind,value=''):
            i=a('access_request',dict(target=name,kind=kind,scopeValue=value,until=day(1),detail='测试'))['id']
            review=dict(id=i,status='批准')
            a('access_review',review,403);m('access_review',review);m('access_review',review,409)
        ask('项目',project)
        self.assertEqual(x('security')['grants'][0]['progress']['title'],'授权测试')
        x('advance',dict(id=project,step=0,detail='测试'),403)
        a('access_revoke',dict(id=x('security')['grants'][0]['rid']))
        self.assertFalse(x('security')['grants'])
        ask('部门','教室');ask('调岗','招生')
        x('orders',None,401)
        x('login',auth);self.assertFalse(x('security')['grants'])
        ask('停用');x('base',None,401);x('login',auth,401)
        ask('启用');x('login',auth)
        key=x('mfa_begin',dict(password=auth['password']))['secret']
        x('mfa_confirm',dict(otp='abc'),401)
        step=int(time.time())//30
        code=identity.otp(key,step-1)
        x('mfa_confirm',dict(otp=code))
        x('security',None,401);x('login',auth,401)
        x('login',dict(auth,otp=code),401)
        x('login',dict(auth,otp=identity.otp(key,step)))
        self.assertTrue(x('security')['enabled'])
    def test_evaluation(self):
        from backend.evaluation import meter
        from ops.regression import run,ready
        a=verify.client('admin')
        a('case_add',dict(country='德国',role='guest',risk='常规',question='缴费怎么确认',expected='工作人员'))
        scores=run()
        self.assertIsNotNone(scores['cited'])
        with transaction() as c:
            self.assertFalse(ready(c))
            with patch.dict(os.environ,MX_TOKEN_RATES=js({'sample':[10,25]})):
                meter(c,'admin','客服','sample',dict(usage=dict(prompt_tokens=100,completion_tokens=200)))
                self.assertAlmostEqual(rows(c,69,state='计量')[0]['cost'],0.006)
            meter(c,'admin','客服','sample',{})
            self.assertIsNone(rows(c,69,state='计量')[0]['cost'])
    def test_analysis(self):
        a=verify.client('admin')
        for page in ['cohort','ops','evaluation']:
            verify.client('student')(page,None,403)
        a('channel_spend',dict(channel='体验',amount='1.001',month=day()[:7]),422)
        a('channel_spend',dict(channel='体验',amount='0',month=day()[:7]))
        self.assertTrue(any(x['spent']==0 for x in a('cohort')['items']))
        if LOCAL_DEMO:
            self.assertEqual(sum(x['total'] for x in a('cohort?batch=sample')['items']),400)
            ids=[]
            for i in range(1,10):ids.extend(x['rid'] for x in a('leads?part=leads&page='+str(i))['leads'] if x.get('synthetic'))
            self.assertEqual(len(set(ids)),400)
            self.assertEqual(len(ids),400)
        a('leads?part=invalid',None,422);a('leads?page=0',None,422)
        for text,risk in [('我要退费','退费退单'),('家里破产','家庭困难'),('伤害自己','紧急关怀')]:
            key=a('case_add',dict(country='德国',role='student',risk=risk,question=text))['id']
            self.assertTrue(a('case_run',dict(id=key))['passed'])
        a('set_duty',dict(name='manager'))
        self.assertEqual(a('ops')['duty'],'manager')
    def test_lease(self):
        with transaction() as c:
            with patch.object(dispatch,'env',return_value='local'),patch.object(dispatch,'TARGETS',('TEST',)):
                rid=put(c,36,'TEST','待投递',dict(kind='测试',target=uid()))
                for i in range(5):
                    t=1000*(i+1)
                    event,_,lease=dispatch.claim(c,t)
                    self.assertIsNone(dispatch.claim(c,t+1))
                    self.assertFalse(dispatch.confirm(c,rid,'stale',True,t))
                    self.assertTrue(dispatch.confirm(c,rid,lease,False,t))
                    self.assertIsNone(dispatch.claim(c,t+2))
                self.assertEqual(fetch(c,36,rid)['state'],'待补偿')
                dispatch.manage(c,'admin','admin','retry_event',dict(id=rid))
                old=dispatch.claim(c,6000)[2];new=dispatch.claim(c,6060)[2]
                self.assertFalse(dispatch.confirm(c,rid,old,True,6061))
                self.assertTrue(dispatch.confirm(c,rid,new,True,6061))
                self.assertFalse(dispatch.confirm(c,rid,new,True,6061))
            x=put(c,20,'care','待介入',dict(case=uid(),level='紧急',title='演练',subject='student'))
            with patch.object(dispatch,'now',return_value=now()+dt.timedelta(minutes=6)):
                dispatch.tick(c);dispatch.tick(c)
            alert=fetch(c,20,rid=x)
            self.assertTrue(alert.get('escalated'));change(c,20,alert,'已处理')
