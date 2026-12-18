import unittest
from pathlib import Path
from backend.release_gate import check
from demo.fixtures.world_fixture import samples
from backend.destinations import TRACKS
from collections import Counter
import json
class Deployment(unittest.TestCase):
    def test_empty(self):
        blocked=check(lambda k:'',production=True)
        for key in ['CONTENT_APPROVED','PUBLIC_ORIGIN','TLS_CERT','TLS_KEY','ADMIN_PASS','SIS','POLICY','CRM']:
            self.assertIn(key,blocked)
    def test_environment_boundaries(self):
        cfg={key:key*12 for key in ('DB_KEY','CACHE_KEY','STORE_KEY','VECTOR_KEY','ADMIN_PASS','SIGN')}
        cfg.update(ADMIN_TOTP='A'*32,ENV='preproduction',HTTPS='1',PUBLIC_ORIGIN='https://127.0.0.1:18785',
            TLS_KEY=__file__,TLS_CERT=__file__,DB_PORT='23965')
        get=lambda k:cfg.get(k,'')
        self.assertFalse(check(get))
        self.assertIn('simulation',check(get,demo=True))
        self.assertTrue(check(get,production=True))
        cfg.update(ENV='production')
        self.assertIn('PUBLIC_ORIGIN',check(get))
        self.assertIn('DB_PORT',check(get))
        cfg.update(PUBLIC_ORIGIN='http://bad.invalid',WORLD_QA='1')
        self.assertIn('simulation',check(get))
        self.assertIn('PUBLIC_ORIGIN',check(get))
        cfg.update(MODELS=json.dumps({'GPT-6.2':{'id':'only','url':'https://model.example.org','token':'SIGN'}}))
        self.assertTrue(any(x.startswith('MODELS') for x in check(get)))
    def test_fixture_balance(self):
        all_rows=list(samples())
        self.assertEqual(len(all_rows),400)
        self.assertEqual(len({x['alias'] for x in all_rows}),400)
        self.assertEqual(all_rows,list(samples()))
        for k in TRACKS:
            applicants=[x for x in all_rows if x['country']==k]
            self.assertEqual(Counter(x['state'] for x in applicants),{'跟进中':25,'签约':15,'流失':10})
            for phase in ('跟进中','签约','流失'):
                group=[x for x in applicants if x['state']==phase]
                self.assertEqual(len({x['major'] for x in group}),3)
                self.assertEqual(len({x['channel'] for x in group}),4)
                self.assertTrue(all(x['education']!='本科毕业' or x['age']>=22 for x in group))
