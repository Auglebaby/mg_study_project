import json
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
from unittest.mock import patch
from fastapi import HTTPException
from backend import activity_log as log
from concurrent.futures import ThreadPoolExecutor

class DurableAudit(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        redirect=patch.object(log,'path',Path(temp.name)/'activity.jsonl')
        redirect.start()
        self.addCleanup(redirect.stop)
        count=patch.object(log,'errors',0)
        count.start()
        self.addCleanup(count.stop)
        log.start()
        self.addCleanup(log.stop)
        self.payload=dict(events=[['button','go','home',5,1735689600000]],tag=log.ticket('registered'),batch='4'*32)
    def test_retry_after_restart(self):
        log.client('registered',self.payload)
        log.stop()
        log.start()
        log.client('different',self.payload)
        with log.lock:
            values=log.db.execute('SELECT body FROM events').fetchall()
        self.assertEqual(len(values),1)
        row=json.loads(values[0][0])
        self.assertEqual(row['actor'],log.alias('registered'))
        self.assertEqual(row['client_ms'],1735689600000)
    def test_no_false_ack_on_storage_failure(self):
        with patch.object(log,'persist',side_effect=sqlite3.OperationalError('full')):
            with self.assertRaises(HTTPException) as err:log.client('registered',self.payload)
            self.assertEqual(err.exception.status_code,503)
        self.assertEqual(log.client('registered',self.payload),{'accepted':1})
    def test_concurrent_receipts(self):
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda _:log.client('registered',self.payload),range(24)))
        with log.lock:
            self.assertEqual(log.db.execute('SELECT COUNT(*) FROM events').fetchone()[0],1)
    def test_reject_partial_batch(self):
        for bad in (['button','raw','home',5],['page','home','home',1,True],['button','go','home',0,'not-time']):
            with self.assertRaises(HTTPException):log.client('registered',dict(self.payload,events=self.payload['events']+[bad]))
        with log.lock:
            self.assertEqual(log.db.execute('SELECT COUNT(*) FROM events').fetchone()[0],0)
    def test_mirror_recovery(self):
        with patch.object(log.sink,'handle',side_effect=OSError('mirror offline')):
            log.client('registered',self.payload)
            for _ in range(100):
                if log.errors:break
                time.sleep(.01)
            self.assertTrue(log.errors)
        log.stop()
        log.start()
        for _ in range(100):
            if log.path.exists() and log.path.stat().st_size:break
            time.sleep(.02)
        self.assertEqual(json.loads(log.path.read_text('utf8'))['name'],'go')
