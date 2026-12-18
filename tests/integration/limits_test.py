"""Run only on a fresh isolated, synthetic test stack. No external endpoints."""
import unittest,concurrent.futures,math
from unittest.mock import patch
from tests.performance.benchmark import require_trial,summarize
from tests.integration.verify import client,encoded
from backend.operations import *
from backend import intake as reader
class Counters:
    def __init__(self,c):self.c=c;self.commands=[]
    def __getattr__(self,n):return getattr(self.c,n)
    def execute(self,sql,*p):self.commands.append(sql);return self.c.execute(sql,*p)
    def executemany(self,sql,p):self.commands.append(sql);return self.c.executemany(sql,p)
class Undo(Exception):pass
class Limits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_trial()
    def test_distribution(self):
        for invalid in ([],[0],[1,-1],[math.inf],[math.nan]):
            with self.assertRaises(ValueError):summarize(invalid)
        values=[4,2,3,1]
        self.assertEqual(summarize(values),{'n':4,'median_ms':2.5,'p95_ms':4})
        self.assertEqual(values,[4,2,3,1])
        self.assertEqual(summarize([3,5,1])['median_ms'],3)
        self.assertEqual(summarize(list(range(1,21)))['p95_ms'],19)
    def test_weekly_reads_only_work(self):
        with self.assertRaises(Undo),transaction() as db:
            c=Counters(db)
            report(c,'manager','manager',dict(kind='员工周报',start=day(),end=day()))
            forbidden=[stmt[:65] for stmt in c.commands if any(tbl(i) in stmt for i in [7,19,21])]
            self.assertFalse(forbidden,forbidden)
            self.assertTrue(all('created' in x.lower().split('where')[-1] and 'where' in x.lower() for x in c.commands if 'SELECT' in x))
            raise Undo()
    def test_batch_query_count(self):
        with self.assertRaises(Undo),transaction() as db:
            c=Counters(db)
            data=dict(name='demo.csv',base64=encoded(('年龄,学历\n'+'19,高中毕业\n'*500).encode()),consent=True)
            with patch.object(reader,'savefile'):
                res=reader.intake(c,'staff','staff',data)
            self.assertEqual(len(res['items']),500)
            self.assertEqual(len({x['rid'] for x in res['items']}),500)
            self.assertLessEqual(len(c.commands),7)
            raise Undo()
    def test_extreme_dates(self):
        with self.assertRaises(HTTPException) as err,transaction() as c:
            report(c,'manager','manager',dict(start='0001-01-01',end='0001-01-01'))
        self.assertEqual(err.exception.status_code,422)
    def test_input_types(self):
        g=client()
        for invalid in (['未知'],True,123,{'other':'bad'}):
            with self.subTest(kind=type(invalid)):g('chat',dict(text=invalid),422)
        for name in (['x.csv'],{},None):
            with self.subTest(name=name):g('intake',dict(name=name,base64='YQ==',consent=True),422)
    def test_malformed_binary(self):
        for name,data in [('fake.txt',b'\x00'*500),('fake.xlsx',b'bad'),('fake.docx',b'invalid'),('empty.csv',b'a,b\n')]:
            with self.subTest(name=name),self.assertRaises(HTTPException) as e:
                parse(dict(name=name,base64=encoded(data)))
            self.assertEqual(e.exception.status_code,422)
    def test_tables(self):
        cases=[(500,1),(501,1),(1,80),(1,81)]
        for n,width in cases:
            with self.subTest(n=n,width=width):
                text=','.join('col'+str(j) for j in range(width))+'\n'+(','.join('a' for _ in range(width))+'\n')*n
                if width>80 or n>500:
                    with self.assertRaises(HTTPException):extract('csv',text.encode())
                else:self.assertEqual(n,len(extract('csv',text.encode())))
        self.assertIn('0',extract('csv','数值\n0'.encode())[0][1])
        self.assertIn('0',sheet([['数值'],[0]],'test')[0][1])
    def test_upload_size(self):
        b=b'A'*(6*1024*1024)
        self.assertEqual(len(decode(encoded(b))),len(b))
        for bad in ['',encoded(b+b'1'),'!bad!']:
            with self.assertRaises(HTTPException):decode(bad)
    def test_failed_object_write_rolls_back(self):
        name='qa-'+uid()
        with self.assertRaises(OSError),transaction() as c,patch.object(reader,'savefile',side_effect=OSError()):
            reader.intake(c,name,'staff',dict(text='19岁 高中毕业',consent=True))
        with transaction() as c:
            for t in [73,74,37]:self.assertFalse(rows(c,t,name))
    def test_invalid_date_window(self):
        m=client('manager')
        for s,e in [(day(),day(-1)),('2026-02-29',day()),(day(-366),day())]:
            m('report',dict(start=s,end=e),422)
    def test_unauthorized_and_no_raw(self):
        parent=client('parent')
        for page in ['admin','leads','reports','team','study','daily']:parent(page,expect=403)
        g=client()
        g('intake',dict(text='A\n---\nB',consent=True),422)
        g('intake',dict(text='19岁',consent=False),422)
    def test_last_page_and_ownership(self):
        staff=client('staff')
        r=staff('intake',dict(name='sheet.csv',base64=encoded(('年龄,学历\n'+'19,高中毕业\n'*500).encode()),consent=True))
        self.assertEqual(len(r['items']),500)
        key='assess?batch='+r['batch']+'&page='
        first=staff(key+'1')
        self.assertEqual(len(first['items']),20)
        self.assertTrue(first['more'])
        self.assertEqual([x['number'] for x in first['items']],list(range(1,21)))
        seen=[x['rid'] for x in first['items']]
        for i in range(2,26):
            page=staff(key+str(i))['items']
            seen.extend(x['rid'] for x in page)
        self.assertEqual(seen,[x['rid'] for x in r['items']])
        last=staff(key+'25')
        self.assertFalse(last['more'])
        self.assertEqual(sorted(x['number'] for x in last['items']),list(range(481,501)))
        self.assertEqual(staff(key+'26')['items'],[])
        client('parent')(key+'1',expect=403)
        staff(key+'0',expect=422)
        self.assertNotIn('raw',js(first))
        self.assertNotIn('subject',js(last))
    def test_duplicate_request_id(self):
        from tests.integration.verify import urllib,http,url
        a=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        with a.open(url+'base') as result:self.assertTrue(json.load(result)['trial'])
        def send(op,data,request_id):
            req=urllib.request.Request(url+op,js(data).encode(),headers={'X-MX':'1','Content-Type':'application/json','X-Request-Id':request_id})
            with a.open(req) as r:return json.load(r)
        send('login',dict(name='staff',password=env('STAFF_PASS')),uid())
        # The test marker is also the draft text. Keep it outside the phone mask.
        request_id=uid().translate(str.maketrans('0123456789','ghijklmnop'))
        row=send('daily',dict(detail=request_id),request_id)
        with self.assertRaises(urllib.error.HTTPError) as duplicate:
            send('daily',dict(detail=request_id),request_id)
        self.assertEqual(duplicate.exception.code,409)
        with transaction() as c:
            c.execute("SELECT count(*) n FROM employee_daily_report WHERE JSON_UNQUOTE(JSON_EXTRACT(data,'$.detail'))=%s",(request_id,))
            self.assertEqual(c.fetchone()['n'],1)
            self.assertEqual(fetch(c,23,row['id'])['detail'],request_id)
    def test_static_revalidation(self):
        from tests.integration import verify
        import urllib.request
        import urllib.error
        a=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        url=verify.url.replace('/api/','/assets/hero.png')
        with a.open(url) as r:
            tag=r.headers['ETag'];self.assertGreater(len(r.read()),100000)
        with self.assertRaises(urllib.error.HTTPError) as hit:
            a.open(urllib.request.Request(url,headers={'If-None-Match':tag}))
        self.assertEqual(hit.exception.code,304)
        with a.open(verify.url+'base') as r:self.assertEqual(r.headers['Cache-Control'],'no-store')
    def test_stale_write_and_pool_recovery(self):
        with transaction() as c:
            rid=put(c,25,'staff','待办',dict(title='冲突测试'))
        with self.assertRaises(HTTPException) as failure,transaction() as c:
            stale=fetch(c,25,rid)
            change(c,25,stale,'已完成')
            change(c,25,stale,'重复写入')
        self.assertEqual(failure.exception.status_code,409)
        with transaction() as c:
            self.assertEqual(fetch(c,25,rid)['state'],'待办')
        close=checkout()
        close.close()
        release(close)
        with transaction() as c:
            self.assertTrue(fetch(c,25,rid))
    def test_advisor_and_permission_scope(self):
        with self.assertRaises(Undo),transaction() as db:
            c=Counters(db)
            self.assertEqual(advisor(c,'国际教育'),'staff')
            self.assertLessEqual(len(c.commands),2)
            raise Undo()
    def test_toctou_and_out_of_order(self):
        a=client('student');t=client('care')
        req=a('leave',dict(due=day(),detail='测试'))['id']
        t('approve',dict(id=req,status='批准',detail='同意'))
        t('approve',dict(id=req,status='驳回',detail='修改'),409)
        booking=a('order',dict(group='实体教育',title='测试'))['id']
        t('advance',dict(id=booking,step=1,detail='跳过'),409)
        t('advance',dict(id=booking,step=0,detail='记录'))
        t('advance',dict(id=booking,step=0,detail='重复'),409)
        self.assertEqual(next(o for o in a('orders')['orders'] if o['rid']==booking)['step'],1)
    def test_rating_out_of_bounds(self):
        a=client('student');t=client('care')
        ticket=a('complaint',dict(detail='课程服务'))['id']
        t('reply',dict(id=ticket,status='待评价',detail='已处理'))
        for value in ('0','6','-1','1.5',False):
            a('rate',dict(id=ticket,star=value),422)
        a('rate',dict(id=ticket,star=5))
        a('rate',dict(id=ticket,star=1),409)
    def test_weights_minimum_and_missing_link(self):
        # Runs on a fresh trial DB before the large benchmark fixtures.
        with self.assertRaises(Undo),transaction() as db:
            c=Counters(db)
            db.execute("SELECT COUNT(*) n FROM crm_lead WHERE state IN ('签约','流失')")
            if db.fetchone()['n']>29:self.skipTest('需要空专项测试库')
            before=rows(db,7,limit=None)
            valid=sum(1 for r in before if r['state'] in ('签约','流失') and r.get('item') and fetch(db,74,r['item']))
            put(db,7,'staff','流失',dict(item=uid()))
            def example(i):
                item=put(db,74,'staff','已确认',dict(plans=assessment('19岁 高中毕业 德语A2 德国' if i%2==0 else '17岁 中职在读')))
                put(db,7,'staff','签约' if i%2==0 else '流失',dict(item=item))
            for i in range(valid,29):example(i)
            with self.assertRaises(HTTPException) as err:tune(c,'manager','manager',{})
            self.assertEqual(err.exception.status_code,409)
            example(29)
            c.commands.clear()
            tune(c,'manager','manager',{})
            self.assertEqual(len(c.commands),2)
            proposed=rows(db,70,state='待审核',limit=1)[0]
            self.assertEqual(sum(proposed['weights']),100)
            self.assertTrue(proposed['title'].startswith('30 '))
            self.assertNotEqual(proposed['weights'],[40,30,20,10])
            raise Undo()
    def test_unconfigured_media(self):
        a=client('student')
        a('voice',dict(base64='YQ==',format='audio/webm'),503)
        a('speak',dict(text='测试'),503)
        b=io.BytesIO()
        Image.new('RGB',(3,2)).save(b,format='PNG')
        a('intake',dict(name='photo.png',base64=encoded(b.getvalue()),consent=True),503)
    def test_repeated_handoff(self):
        guest=client()
        with transaction() as db:
            db.execute("SELECT COUNT(*) n FROM handoff_case")
            before=db.fetchone()['n']
        for _ in range(4):self.assertTrue(guest('chat',dict(text='我要退费'))['handoff'])
        with transaction() as db:
            db.execute("SELECT COUNT(*) n FROM handoff_case")
            self.assertEqual(before+1,db.fetchone()['n'])
    def test_session_limit_isolation(self):
        visitor=client()
        for _ in range(15):visitor('chat',dict(text='你好'))
        visitor('chat',dict(text='你好'),429)
        self.assertTrue(visitor('chat',dict(text='我要退费'))['handoff'])
        self.assertTrue(client()('chat',dict(text='你好'))['answer'])
    def test_claim_race(self):
        clients=[client('staff'),client('manager')]
        rid=clients[0]('prospect',dict(interest='课程',channel='测试',consent=True))['id']
        def attempt(f):
            try:return bool(f('claim',dict(id=rid))['id'])
            except AssertionError as err:
                if err.args[0][1]!=409:raise
                return False
        with concurrent.futures.ThreadPoolExecutor(2) as workers:
            self.assertEqual(sum(workers.map(attempt,clients)),1)
        with transaction() as c:self.assertTrue(fetch(c,7,ref=rid))
if __name__=='__main__':
    require_trial()
    unittest.main(verbosity=2)
