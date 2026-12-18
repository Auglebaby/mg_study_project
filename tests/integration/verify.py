"""Only for the separate disposable integration environment; exercises real HTTP."""
import http.cookiejar,unittest,urllib.request,urllib.error,sys
from openpyxl import Workbook
from backend.business import *
url='http://127.0.0.1:18779/api/'
def encoded(b):return base64.b64encode(b).decode()
def pdf():
    content=b'BT /F1 14 Tf 10 40 Td (Mechanical 18 A2) Tj ET'
    parts=[b'<</Type/Catalog/Pages 2 0 R>>',b'<</Type/Pages/Kids[3 0 R]/Count 1>>',b'<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 300]/Resources<</Font<</F1 4 0 R>>>>/Contents 5 0 R>>',b'<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>',b'<</Length %d>>\nstream\n'%len(content)+content+b'\nendstream']
    b=b'%PDF-1.4\n';off=[]
    for i,o in enumerate(parts,1):off.append(len(b));b+=b'%d 0 obj\n'%i+o+b'\nendobj\n'
    x=len(b)
    return b+b'xref\n0 6\n0000000000 65535 f \n'+b''.join(b'%010d 00000 n \n'%v for v in off)+b'trailer\n<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF'%x
def client(role=None):
    a=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def call(op,d=None,expect=200):
        req=urllib.request.Request(url+op,None if d is None else js(d).encode(),headers={'X-MX':'1','Content-Type':'application/json','X-Request-Id':uid()})
        try:
            with a.open(req,timeout=25) as resp:v=json.loads(resp.read());code=resp.status
        except urllib.error.HTTPError as e:v=json.loads(e.read());code=e.code
        if code!=expect:raise AssertionError((op,code,expect,v.get('detail','unexpected success')))
        return v
    base=call('base')
    if LOCAL_DEMO:
        if not (url=='http://127.0.0.1:18780/api/' and ROOT.name.startswith('mx-check-') and base.get('demo')):
            raise RuntimeError('仅限隔离测试副本')
    elif not base.get('trial'):raise RuntimeError('目标服务不是临时试用栈')
    if role:call('login',dict(name=role,password=env(role.upper()+'_PASS')))
    return call
class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.performance.benchmark import require_trial
        require_trial()
        cls.users={r:client(r) for r in ['student','parent','staff','care','admin','finance','manager','school']}
    def test_01_storage(self):
        self.assertTrue(all(readiness().values()))
        with transaction() as c:
            c.execute('SELECT COUNT(*) n FROM information_schema.referential_constraints WHERE constraint_schema=DATABASE()')
            self.assertEqual(c.fetchone()['n'],0)
        key=uid();savefile(key,b'mx');self.assertEqual(getfile(key),b'mx')
        index(key,'石榴样例'+key);self.assertIn(key,recall('石榴样例'+key))
    def test_02_boundary(self):
        for age,expected in [(17,False),(18,True),(35,True),(36,False),(None,False)]:
            with self.subTest(age=age):
                plans=assessment((str(age)+'岁' if age else '')+' 高中毕业 德语A2 机械装配')
                self.assertEqual(2,len(plans))
                de=next(x for x in plans if x['title']=='德国双元制')
                self.assertEqual(de['status']=='可咨询',expected)
                self.assertEqual(de['special'],'工业机械师')
        self.assertTrue('9+6' in assessment('17岁 中职在读 航空')[0]['plus'])
    def test_03_files(self):
        g=client();self.assertIsNone(g('intake',{'text':'18岁 高中毕业 德语B1','consent':True})['batch'])
        s=self.users['staff'];b=io.BytesIO();wb=Workbook()
        for row in [['年龄','学历','方向'],[19,'高中毕业','电气控制'],[17,'中职在读','航空']]:wb.active.append(row)
        wb.save(b)
        d={'base64':encoded(b.getvalue()),'name':'数据.xlsx','consent':True}
        g('intake',d,422)
        res=s('intake',d)
        self.assertEqual(len(res['items']),2)
        self.assertIn('第 3 行',res['items'][1]['source'])
        self.assertNotIn('raw',res['items'][0])
        with transaction() as c:self.assertEqual(BOX.decrypt(getfile(fetch(c,73,res['batch'])['object'])),b.getvalue())
        word=io.BytesIO()
        with zipfile.ZipFile(word,'w') as z:z.writestr('word/document.xml','<w:document xmlns:w="urn:word"><w:p><w:t>17岁 中职在读</w:t></w:p></w:document>')
        for name,b in [('x.docx',word.getvalue()),('x.pdf',pdf()),('x.txt',b'College'),('x.csv','年龄,学历\n19,高中毕业'.encode())]:
            with self.subTest(ext=name):self.assertEqual(len(s('intake',dict(name=name,base64=encoded(b),consent=True))['items']),1)
        s('intake',dict(name='损坏.pdf',base64=encoded(b'bad'),consent=True),422)
        s('intake',dict(text='无授权'),422)
    def test_04_claim(self):
        s=self.users['staff'];p=self.users['parent']
        item=s('intake',dict(text='19岁 高中毕业 德语A2',consent=True))['items'][0]
        x=s('prospect',dict(id=item['rid'],confirm=True,consent=True))['id']
        p('claim',dict(id=x),403)
        lead=s('claim',dict(id=x))['id'];s('claim',dict(id=x),409)
        s('follow',dict(id=lead,detail='核实语言'))
        s('finish',dict(id=lead,status='签约',detail='合成数据'))
        self.assertTrue(any(a['lead']==lead for a in s('leads')['customers']))
        p('reports',expect=403);s('reports',expect=403)
        self.assertGreater(self.users['manager']('report',dict(start=day(),end=day()))['sections'][0][1][2],0)
    def test_05_care(self):
        s=self.users['student'];p=self.users['parent'];t=self.users['care']
        x=s('leave',dict(due=day(),detail='事假'))['id']
        p('approve',dict(id=x,status='批准',detail='同意'),403)
        t('approve',dict(id=x,status='批准',detail='同意'))
        self.assertEqual(s('help')['leave'][0]['state'],'批准')
        x=s('complaint',dict(detail='设施反馈'))['id']
        t('reply',dict(id=x,status='待评价',detail='已检修'))
        s('rate',dict(id=x,star=2))
        self.assertEqual(s('help')['complaint'][0]['state'],'重新打开')
        for op in ['grade','progress','deadline']:
            t(op,dict(student='student',detail='记录',title='测试',due=day()))
        p('study',expect=403)
        self.assertTrue(s('study')['grades'])
        self.assertTrue(s('base')['tasks'])
    def test_06_chat(self):
        g=client();
        self.assertFalse(g('chat',{'text':'退费政策是什么'}).get('handoff'))
        for q in ['无法识别甲','你好','无法识别甲','你好','请问无法识别甲']:result=g('chat',dict(text=q))
        self.assertTrue(result['handoff'])
        g=client()
        for q in ['未知甲','未知乙','未知丙']:result=g('chat',dict(text=q))
        self.assertTrue(result['handoff'])
        for q in ['我要退费','家里破产了','我不想活了']:self.assertTrue(g('chat',dict(text=q))['handoff'])
        self.assertGreaterEqual(len(self.users['care']('base')['alerts']),3)
        self.assertFalse(self.users['parent']('base')['alerts'])
        self.assertIn('18',g('chat',{'text':'德国双元制咨询要求'})['answer'])
    def test_07_events(self):
        s=self.users['student'];staff=self.users['staff']
        a=staff('activity',dict(title='开放日',due=day(),detail='校园',cap='1'))['id']
        x=s('book',dict(id=a))['id']
        self.users['parent']('book',dict(id=a),409)
        s('cancel',dict(id=x));s('book',dict(id=a))
    def test_08_fulfilment(self):
        from backend.operations import STEPS
        s=self.users['student'];staff=self.users['staff'];f=self.users['finance'];m=self.users['manager']
        for group,steps in STEPS.items():
            order=s('order',dict(title='测试',group=group))['id']
            for i,(_,idx) in enumerate(steps):
                (s if idx==50 else staff)('advance',dict(id=order,step=i,due=day(),detail='完成'))
        fee=f('fee',dict(id=order,title='课时',year='本年',amount='30',currency='CNY',due=day()))['id']
        self.assertFalse(s('orders')['standards'])
        f('publishfee',dict(id=fee),403)
        x=m('publishfee',dict(id=fee))['id'];f('verifyfee',dict(id=x,status='核验通过'))
        self.assertEqual('核验通过',s('orders')['fees'][0]['state'])
    def test_09_knowledge(self):
        a=self.users['admin'];g=client();q='橄榄花'+uid()[:4]
        x=a('kb',dict(title=q,detail='新知识条目示例',scope='公共',until=day(1),source='测试'))['id']
        a('publish',dict(id=x));self.assertIn(q,g('chat',dict(text=q))['sources'])
        a('publish',dict(id=x));self.assertNotIn(q,g('chat',dict(text=q))['sources'])
    def test_10_drafts(self):
        s=self.users['staff'];m=self.users['manager']
        self.assertTrue(s('chat',dict(text='写日报 今天接待客户'))['page']=='daily')
        x=s('daily',dict(detail='测试日报'))['id']
        s('edit',dict(id=x,kind='daily',detail='已改'))
        self.assertFalse(any(r['rid']==x for r in m('daily')['daily']))
        s('submit',dict(id=x))
        self.assertTrue(any(r['rid']==x for r in m('daily')['daily']))
    def test_11_personal(self):
        s=self.users['student'];care=self.users['care']
        x=s('intake',dict(text='18岁 高中毕业 德语A2',consent=True))['items'][0]['rid']
        self.users['parent']('recheck',dict(id=x,text='18岁'),403)
        s('recheck',dict(id=x,text='17岁 中职在读 酒店'))
        self.assertTrue(s('chat',dict(text='学历提升建议')).get('offer'))
        self.assertIn('酒店',s('chat',dict(text='学历提升建议',personal=True))['answer'])
        k=s('leave',dict(due=day(),detail='病假'))['id']
        proposal=care('chat',dict(text='同意student的请假申请')).get('proposal',{})
        self.assertEqual(k,proposal.get('id'))
        self.assertEqual('待审批',s('help')['leave'][0]['state'])
        care('approve',dict(id=k,status='批准',detail='同意'))
        care('sync',dict(student='student',source='SIS'),200 if LOCAL_DEMO else 503)
    def test_12_model_fallback(self):
        from unittest.mock import patch
        from backend import dialogue
        models={name:dict(url='http://127.0.0.1',token='DUMMY',id=str(n)) for n,name in enumerate(dialogue.MODEL_NAMES)}
        sequence=[]
        def respond(url,payload,*args,**keys):
            n=int(payload['model']);sequence.append(n)
            if n==2:raise TimeoutError()
            return {'choices':[{'message':{'content':'{"allow":true}' if '审核员' in payload['messages'][0]['content'] else '通过备用模型'}}]}
        with patch.dict(os.environ,{'MX_MODELS':js(models)}),patch('backend.dialogue.request_json',side_effect=respond),transaction() as c:
            self.assertEqual('通过备用模型',dialogue.model(c,'客服','staff','测试',{}))
            self.assertEqual([1,2,1,3,1],sequence)
        with patch.dict(os.environ,{'MX_MODELS':js(models)}),patch('backend.dialogue.request_json',side_effect=TimeoutError()),transaction() as c:
            self.assertIsNone(dialogue.model(c,'客服','staff','测试',{}))
    def test_14_connector_contracts(self):
        from unittest.mock import patch
        from backend.insights import sync_external
        from backend import server
        actor='care'
        testing=uid()
        response=dict(items=[dict(student='student',externalId=testing,title='课程截止',detail='更新材料',due=day(7))])
        with patch('backend.insights.remote',return_value=response),transaction() as c:
            for expected in ['1','0']:
                r=sync_external(c,actor,actor,dict(source='SIS',student='student'))
                self.assertIn(expected,r['message'])
            response['items'][0]['student']='wrong-owner'
            with self.assertRaises(HTTPException):sync_external(c,actor,actor,dict(source='SIS',student='student'))
        with patch('backend.server.remote',return_value={'text':'测试转写'}),transaction() as c:
            self.assertIn('转写',server.action(c,actor,actor,'voice',dict(base64='YQ==',format='audio/webm'),testing)['text'])
        with patch('backend.server.remote',return_value={'base64':'YQ=='}),transaction() as c:
            self.assertEqual('YQ==',server.action(c,actor,actor,'speak',dict(text='朗读'),testing)['audio'])
        with patch.dict(os.environ,{'MX_OCR':'http://127.0.0.1'}),patch('backend.intake.remote',return_value={'text':'识别成功'}):
            b=io.BytesIO()
            Image.new('RGB',(3,2)).save(b,format='PNG')
            self.assertEqual(extract('png',b.getvalue())[0][1],'识别成功')
        with patch.dict(os.environ,{'MX_ERP':'http://127.0.0.1'}),patch('backend.server.remote',side_effect=[TimeoutError(),{'accepted':True}]),transaction() as c:
            rid=put(c,36,'ERP','待投递',dict(target=testing,kind='测试'))
            for state in ['待重试','已投递']:
                server.settings(c,'admin','admin','send',dict(id=rid))
                self.assertEqual(state,fetch(c,36,rid)['state'])
    def test_15_hidden_data_and_scope(self):
        from unittest.mock import patch
        from backend import dialogue
        with transaction() as c:
            key='测试'+uid()[:6]
            put(c,9,'admin','已发布',dict(title=key,scope='员工',until=day(),detail='内部员工资料'))
            self.assertFalse(any(x['title']==key for x in dialogue.retrieve(c,key,'student')))
            self.assertTrue(any(x['title']==key for x in dialogue.retrieve(c,key,'staff')))
            with patch.dict(os.environ,{'MX_BLOCKLIST':key}):
                self.assertFalse(any(x['title']==key for x in dialogue.retrieve(c,key,'staff')))
        g=client()
        g('admin',expect=403);g('leads',expect=403)
        self.assertNotIn('hash',js(self.users['staff']('team')))
        self.assertNotIn('raw',js(self.users['staff']('assess')))
    def test_16_report_isolation(self):
        m=self.users['manager']
        for kind,heading,span in [('客户经营分析','来源或负责人',10),('员工日报','工作汇总',1),('员工周报','工作汇总',7),('学生关怀周报','关怀概况',7),('投诉处理周报','受理概况',7)]:
            with self.subTest(kind=kind):
                a=m('report',dict(kind=kind,start=day(-9),end=day()))
                self.assertEqual(a['start'],day(1-span))
                self.assertEqual(a['sections'][0][0][0],heading)
                if kind!='客户经营分析':self.assertNotIn('签约率',js(a))
                if kind=='学生关怀周报':
                    self.assertNotIn('负责人',js(a))
                    self.assertIn('隐藏',js(a))
        m('report',dict(kind='未知模板',start=day(),end=day()),422)
    def test_17_week_periods(self):
        m=self.users['manager']
        examples=[("2024-02-29","2024-02-23"),("2025-01-02","2024-12-27"),
                  ("2025-03-01","2025-02-23"),("2025-06-15","2025-06-09"),
                  ("2024-03-04","2024-02-27")]
        for end,expected in examples:
            with self.subTest(end=end):
                result=m('report',dict(start=end,end=end,kind='员工周报'))
                self.assertEqual((result['start'],result['end']),(expected,end))
                self.assertEqual((dt.date.fromisoformat(end)-dt.date.fromisoformat(expected)).days,6)
    def test_13_explicit_consent(self):
        s=self.users['student'];staff=self.users['staff'];g=client()
        phone='139'+str(secrets.randbelow(100000000)).zfill(8)
        args=dict(interest='双元制',channel='测试',phone=phone)
        g('prospect',args,422)
        x=g('prospect',dict(**args,consent=True))['id']
        lead=staff('claim',dict(id=x))['id']
        self.assertEqual(phone,staff('contact',dict(id=lead))['message'])
        s('withdraw',dict(id=x),403)
        g('withdraw',dict(id=x));staff('contact',dict(id=lead),409)
if __name__=='__main__':
    if env('DB_PORT')!='23965' or env('MODELS'):sys.exit('仅允许独立测试栈、无外部模型')
    unittest.main(verbosity=2)
