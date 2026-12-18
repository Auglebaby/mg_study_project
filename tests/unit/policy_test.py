import csv, json, os, re, unittest, math
from collections import defaultdict
from pathlib import Path
from unittest.mock import patch
from backend import storage as db
from backend import dialogue as chat
from backend import insights
from backend import server
from tests.performance.benchmark import require_trial

root = Path(__file__).resolve().parents[2]

class Policy(unittest.TestCase):
    def test_schema(self):
        self.assertEqual(len(set(db.tables)), 75)
        sql = (root/'database/schema.sql').read_text('utf8')
        self.assertNotRegex(sql.lower(), r'\b(?:foreign\s+key|references)\b')
        self.assertEqual([q.strip() for q in re.sub(r'(?m)^--.*','',sql).split(';') if q.strip()],
                         [db.ddl(i) for i in range(1,76)])
        self.assertEqual(sql.count('ix_created'),5)

    def test_deployment(self):
        for name, port in [('compose.yaml',23961),('qa-compose.yaml',23965)]:
            config=(root/'deploy'/name).read_text('utf8')
            self.assertEqual(re.findall(r'ports:\s*\["127\.0\.0\.1:(\d+):\d+"\]',config),
                             list(map(str,[port,23962,23963,23964])))
            self.assertEqual(config.count('ports:'),4)
            self.assertNotIn('network_mode:',config)
            for key in ['DISABLE_TELEMETRY: "true"','AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED: "false"',
                        'ENABLE_API_BASED_MODULES: "false"','AUTHENTICATION_APIKEY_ENABLED: "true"']:
                self.assertIn(key,config)
            self.assertEqual('tmpfs:' in config,port==23965)
        self.assertTrue({'.env','.env.*'} <= set((root/'.gitignore').read_text().splitlines()))
        for url in ['http://example.invalid','ftp://localhost','//example.invalid']:
            with self.assertRaises(ValueError):db.request_json(url)

    def test_trial_fence(self):
        for key in ['MODELS','ASR','TTS','OCR','NOTIFY','SIS','CRM','ERP','EMBED','OA','POLICY','DB_PORT']:
            with patch.dict(os.environ,{'MX_DB_PORT':'23965','MX_'+key:'invalid'},clear=True):
                with self.assertRaises(SystemExit):require_trial()

    def test_cookie(self):
        from unittest.mock import Mock
        response=Mock()
        with patch.object(server,'cache') as cache:
            server.new_session(response,'guest')
            self.assertEqual(cache.setex.call_args.args[1],28800)
            flags=response.set_cookie.call_args.kwargs
            self.assertEqual(flags['max_age'],28800)
            self.assertTrue(flags['httponly'])
            self.assertEqual(flags['samesite'],'strict')

    def test_memory(self):
        for role in ['guest','student']:
            with patch.object(chat,'cache') as cache, patch.object(chat,'slow'), patch.object(chat,'fetch',return_value=None), \
                 patch.object(chat,'controlled',return_value=('',None)), patch.object(chat,'put'), \
                 patch.object(chat,'retrieve',return_value=[dict(title='公开',detail='内容',rid='a')]), \
                 patch.object(chat,'model',return_value='已解答') as model:
                cache.get.return_value='{}'
                for n in range(9):
                    chat.chat(None,'u',role,{'text':f'私有问题{n}'},'sid')
                    key,ttl,value=cache.setex.call_args.args
                    self.assertEqual((key,ttl),('ctx:sid',1800))
                    cache.get.return_value=value
                history=json.loads(value).get('recent',[])
                self.assertEqual(history,[] if role=='guest' else [f'私有问题{i}' for i in range(3,9)])
                self.assertEqual(model.call_args.args[-1]['近期'],history[-4:-1])
                if role=='guest':self.assertNotIn('私有问题',value)

    def test_knowledge_bounds(self):
        with patch.dict(os.environ,{'MX_BLOCKLIST':'禁用','MX_EMBED':''}):
            self.assertEqual(len(db.embed('课程')),512)
            data=[dict(rid=str(i),title='课程',detail=text,scope=scope,until=until)
                  for i,(scope,until,text) in enumerate([('员工',None,'课程'),('公共',db.day(-1),'课程'),
                    ('公共',None,'禁用'),('公共',None,'保录取')]+[('公共',db.day(),'介绍')]*5)]
            with patch.object(chat,'rows',return_value=data) as rows,patch.object(chat,'recall',side_effect=TimeoutError):
                hits=chat.retrieve(None,'课程','guest')
                self.assertEqual(rows.call_args.kwargs['state'],'已发布')
                self.assertEqual([d['rid'] for d in hits],['4','5','6'])

    def test_routes(self):
        self.assertEqual(set(chat.ROUTES),set(chat.BOUND)|{'审核'})
        for order in chat.ROUTES.values():self.assertEqual(sorted(order),list(range(4)))
        for malformed in ['null','[]','42','{"GPT-6.2":null}']:
            self.assertEqual(chat.model_configs(malformed),{})
        configs={name:dict(id='same',url='https://example.invalid',token='TOKEN') for name in chat.MODEL_NAMES}
        with patch.dict(os.environ,{'MX_MODELS':json.dumps(configs)}),patch.object(chat,'request_json') as call:
            for agent in chat.BOUND:self.assertIsNone(chat.model(None,agent,'u','问题',{}))
            call.assert_not_called()

    def test_dual_review(self):
        configs={name:dict(id=str(i),url='https://example.invalid',token='TOKEN') for i,name in enumerate(chat.MODEL_NAMES)}
        def result(text):return {'choices':[{'message':{'content':text}}]}
        for agent in chat.BOUND:
            with patch.dict(os.environ,{'MX_MODELS':json.dumps(configs)}),patch.object(chat,'put'), \
                 patch.object(chat,'request_json') as call:
                call.side_effect=[result('{"allow":"true"}')]
                self.assertIsNone(chat.model(None,agent,'u','问题',{}))
                call.side_effect=[result('{"allow":true}'),result('内容'),result('{"allow":true}')]
                self.assertEqual(chat.model(None,agent,'u','问题',{}),'内容')
                before,writer,after=[c.args[1]['model'] for c in call.call_args_list[-3:]]
                self.assertEqual(writer,str(chat.ROUTES[agent][0]))
                self.assertNotIn(writer,[before,after])

    def test_external_rows(self):
        with patch.object(insights,'student',return_value='student'),patch.object(insights,'remote') as remote, \
             patch('backend.business.fetch',return_value=dict(role='student',state='启用',teacher='care')):
            for response in [None,[],{},dict(items=[1]),dict(items=[{}]*101),dict(items=[{'student':'other'}])]:
                remote.return_value=response
                with self.assertRaises(db.HTTPException):insights.sync_external(None,'care','care',{'source':'SIS'})

    def test_risk_before_marketing(self):
        for text,kind in [('我要退费','退费退单'),('家里破产','家庭困难'),('想伤害自己','紧急关怀'),('转人工','要求人工')]:
            with patch.object(chat,'slow') as slow,patch.object(chat,'escalate') as route:
                self.assertTrue(chat.chat(None,'u','guest',dict(text=text),'sid')['handoff'])
                route.assert_called_once_with(None,'u',kind,'sid')
                slow.assert_not_called()
        for text in ['退费政策','我不退单']:self.assertFalse(chat.risk(text))

    def test_forget(self):
        with patch.object(server,'cache') as cache, patch.object(server,'fetch',return_value={'interest':'课程'}) as fetch, \
             patch.object(server,'change') as change:
            server.action(None,'u','student','forget',{},'sid')
            cache.delete.assert_called_once_with('ctx:sid')
            fetch.assert_called_once_with(None,6,ref='u')
            self.assertEqual(change.call_args.kwargs['d'],{'interest':''})

    def test_context_reset(self):
        with patch.object(chat,'cache') as cache,patch.object(chat,'slow'),patch.object(chat,'controlled',return_value=('',None)), \
             patch.object(chat,'retrieve',side_effect=[[],[],[dict(title='题',detail='答案',rid='x')],[]]), \
             patch.object(chat,'model',return_value=None):
            cache.get.return_value='{}'
            for expected in (1,2,0,1):
                answer=chat.chat(None,'u','guest',{'text':'陌生主题'},'sid')
                self.assertFalse(answer['handoff'])
                cache.get.return_value=cache.setex.call_args.args[-1]
                state=json.loads(cache.get.return_value)
                self.assertEqual(state['run'],expected)
                self.assertEqual(state['failures'].get(state['last'],0),expected)

    def test_blocklist(self):
        configs={name:dict(id=str(i),url='https://example.invalid',token='TOKEN') for i,name in enumerate(chat.MODEL_NAMES)}
        with patch.dict(os.environ,{'MX_BLOCKLIST':'禁止语|禁用词','MX_MODELS':json.dumps(configs)}), \
             patch.object(chat,'slow'),patch.object(chat,'put'),patch.object(chat,'request_json') as call:
            text=chat.chat(None,'u','guest',dict(text='提问禁用词'),'sid')['answer']
            self.assertNotIn('禁用词',text)
            call.assert_not_called()
            def response(url,payload,*args,**kwargs):
                output='{"allow":true}' if '审核员' in payload['messages'][0]['content'] else '禁止语'
                return {'choices':[{'message':{'content':output}}]}
            call.side_effect=response
            self.assertIsNone(chat.model(None,'客服','u','问题',{}))
            self.assertEqual(call.call_count,8)

    def test_evidence(self):
        groups=defaultdict(list)
        with (root/'tests/performance/legacy.csv').open(encoding='utf-8-sig') as fp:
            records=csv.reader(fp)
            next(records)
            for wave,op,version,index,ms,digest in records:
                self.assertTrue(math.isfinite(float(ms)) and float(ms)>0)
                self.assertRegex(digest,r'^[a-f0-9]{64}$')
                groups[wave,op,version].append(int(index))
        self.assertEqual(len(groups),20)
        for group in groups.values():self.assertEqual(sorted(group),list(range(1,8)))
