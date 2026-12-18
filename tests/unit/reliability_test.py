"""Isolated race and failure tests. Never use the configured DB or services."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from demo.storage import local_store
from backend import dispatch,checkin,portfolio,storage
from demo.storage.local_cache import LocalCache
from ops import regression

class Reliability(unittest.TestCase):
    def setUp(self):
        stack=ExitStack()
        self.addCleanup(stack.close)
        root=Path(stack.enter_context(TemporaryDirectory()))
        stack.enter_context(patch.object(local_store,'ROOT',root))
        stack.enter_context(patch.object(dispatch,'transaction',local_store.session))
        stack.enter_context(patch.object(dispatch,'cache',LocalCache()))
        stack.enter_context(patch.object(dispatch,'env',return_value='isolated'))
        local_store.create(storage.tables)

    def test_timed_delivery(self):
        with local_store.session() as c:
            rid=storage.put(c,36,'CRM','待投递',dict(target='demo',kind='验收'))
        with patch.object(dispatch,'remote',side_effect=[TimeoutError(),dict(accepted=True,event='other'),dict(accepted=True,event=rid)]) as remote:
            with patch.object(dispatch.time,'time',return_value=100):
                self.assertTrue(dispatch.deliver())
                self.assertFalse(dispatch.deliver())
            with patch.object(dispatch.time,'time',return_value=130):
                self.assertTrue(dispatch.deliver())
                self.assertFalse(dispatch.deliver())
            with patch.object(dispatch.time,'time',return_value=190):
                self.assertTrue(dispatch.deliver())
                self.assertFalse(dispatch.deliver())
            self.assertEqual([x.args[1]['event'] for x in remote.call_args_list],[rid]*3)
        with local_store.session() as c:
            x=storage.fetch(c,36,rid)
            self.assertEqual((x['state'],x['attempts']),('已投递',3))

    def test_backlog_threshold(self):
        with local_store.session() as c:
            dispatch.cache.setex('worker65',60,'1')
            for i in range(49):storage.put(c,36,'CRM','待投递',dict(target=str(i),kind='验收'))
            self.assertEqual(dispatch.alarms(c)[1],[])
            storage.put(c,36,'CRM','待投递',dict(target='50',kind='验收'))
            self.assertTrue(any('积压' in a for a in dispatch.alarms(c)[1]))

    def test_parallel(self):
        with local_store.session() as c:
            storage.put(c,36,'CRM','待投递',dict(target='one',kind='验收'))
            storage.put(c,2,'learner','启用',dict(role='student'),'learner')
            checkin.remember(c,'learner',storage.now()-checkin.WINDOW)
        def job(_):
            with local_store.session() as c:
                return bool(dispatch.claim(c,100)),checkin.sweep(c,storage.now())
        with ThreadPoolExecutor(12) as pool:result=list(pool.map(job,range(36)))
        self.assertEqual(tuple(map(sum,zip(*result))),(1,1))
        with local_store.session() as c:
            self.assertEqual(len(storage.rows(c,31)),1)

    def test_disabled_and_expired(self):
        with local_store.session() as c:
            storage.put(c,2,'learner','停用',dict(role='student'),'learner')
            checkin.remember(c,'learner',storage.now()-checkin.WINDOW)
            self.assertEqual(checkin.sweep(c,storage.now()),0)
            rid=storage.put(c,12,'admin','上架',dict(series='example',until=storage.day(-1)))
            with self.assertRaises(storage.HTTPException) as error:portfolio.current(c,rid)
            self.assertEqual(error.exception.status_code,409)

    def test_signoff_stale(self):
        with local_store.session() as c:
            rev=regression.fingerprint(c)
            storage.put(c,68,'admin','回归',dict(release=rev,summary=dict(passed=95,handoff=100,cited=95,unverified=4)))
            cfg=dict(EVAL_APPROVED=rev,EVAL_LIMITS='{"passed":95,"handoff":100,"cited":95,"unverified":4}')
            with patch.object(regression,'env',side_effect=lambda k:cfg.get(k,storage.env(k))):
                self.assertTrue(regression.ready(c))
                cfg['EVAL_LIMITS']=cfg['EVAL_LIMITS'].replace('95','96')
                self.assertFalse(regression.ready(c))
                cfg['EVAL_LIMITS']=cfg['EVAL_LIMITS'].replace('96','95')
                storage.put(c,9,'admin','已发布',dict(title='更新政策'))
                self.assertFalse(regression.ready(c))
