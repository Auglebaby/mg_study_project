"""Single-machine synthetic-data backend. Never selected by a failed MySQL connection."""
import datetime as dt
import json
import sqlite3
import queue
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / 'local' / 'demo'
ROOT.mkdir(parents=True, exist_ok=True)

def adapt(sql):
    return (sql.replace('%s','?').replace(' FOR UPDATE','')
            .replace('CHAR CHARACTER SET ascii','TEXT').replace(' AS UNSIGNED',' AS INTEGER')
            .replace('IF(JSON_EXTRACT','IIF(JSON_EXTRACT'))

def params(seq):
    return tuple(x.isoformat(' ') if isinstance(x,dt.datetime) else
                 x.isoformat() if isinstance(x,dt.date) else x for x in seq)

def as_record(row):
    if row is None:return None
    result=dict(row)
    for field in ('created','updated'):
        if field in result:result[field]=dt.datetime.fromisoformat(result[field])
    return result

class Cursor:
    def __init__(self, db):
        self.inner=db.cursor()

    @property
    def rowcount(self):
        return self.inner.rowcount

    def execute(self,sql,args=()):
        self.inner.execute(adapt(sql),params(args))
        return self.rowcount

    def executemany(self,sql,entries):
        self.inner.executemany(adapt(sql),map(params,entries))
        return self.rowcount

    def fetchone(self):
        return as_record(self.inner.fetchone())

    def fetchall(self):
        return [as_record(row) for row in self.inner.fetchall()]

_pool_root=ROOT
_connections=queue.LifoQueue(8)

def _connection(root):
    if root==_pool_root:
        try:return _connections.get_nowait()
        except queue.Empty:pass
    return sqlite3.connect(root/'business.sqlite3',timeout=15,isolation_level=None,check_same_thread=False)

@contextmanager
def session(readonly=False):
    root=ROOT
    db=_connection(root)
    db.row_factory=sqlite3.Row
    db.create_function('JSON_UNQUOTE',1,lambda x:x)
    try:
        db.execute('BEGIN' if readonly else 'BEGIN IMMEDIATE')
        # Release unfinished statements before this connection can move to another worker.
        cursor=Cursor(db)
        try:
            yield cursor
        finally:
            cursor.inner.close()
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        if root!=_pool_root or db.in_transaction:db.close()
        else:
            try:_connections.put_nowait(db)
            except queue.Full:db.close()

def create(tables):
    with session() as c:
        for name in tables:
            c.execute(f"""CREATE TABLE IF NOT EXISTS {name} (
                rid TEXT PRIMARY KEY,owner TEXT NOT NULL,state TEXT NOT NULL,
                revision INTEGER NOT NULL DEFAULT 1,data TEXT NOT NULL CHECK(json_valid(data)),
                refkey TEXT UNIQUE,created TEXT NOT NULL,updated TEXT NOT NULL)""")
            c.execute(f'CREATE INDEX IF NOT EXISTS {name}_owner ON {name}(owner,state,updated)')
            c.execute(f'CREATE INDEX IF NOT EXISTS {name}_date ON {name}(created)')
            if name in ('crm_lead','crm_follow_up','prospect_profile','formal_customer_profile'):
                c.execute(f'CREATE INDEX IF NOT EXISTS {name}_timeline ON {name}(created,rid)')
                c.execute(f'CREATE INDEX IF NOT EXISTS {name}_page ON {name}(owner,created,rid)')
    with auxiliary() as db:
        db.execute('CREATE TABLE IF NOT EXISTS files (key TEXT PRIMARY KEY, content BLOB NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS vectors (rid TEXT PRIMARY KEY, features TEXT NOT NULL)')

@contextmanager
def auxiliary():
    db=sqlite3.connect(ROOT/'assets.sqlite3',timeout=10)
    try:
        with db:yield db
    finally:db.close()

class FileStore:
    def put_object(self,bucket,key,stream,size,content_type):
        with auxiliary() as db:
            db.execute('INSERT INTO files VALUES (?,?)',(key,stream.read(size)))

    def remove_object(self,bucket,key):
        with auxiliary() as db:db.execute('DELETE FROM files WHERE key=?',(key,))

    def read(self,key):
        with auxiliary() as db:
            row=db.execute('SELECT content FROM files WHERE key=?',(key,)).fetchone()
            if row is None:raise FileNotFoundError()
            return row[0]

def upsert_vector(rid,features):
    with auxiliary() as db:
        db.execute('INSERT OR REPLACE INTO vectors VALUES (?,?)',(rid,json.dumps(features)))

def nearest(query):
    with auxiliary() as db:
        scores=((rid,sum(a*b for a,b in zip(query,json.loads(vector))))
                for rid,vector in db.execute('SELECT rid,features FROM vectors'))
        return dict(sorted(scores,key=lambda item:-item[1])[:20])

def status(tables):
    db=sqlite3.connect(ROOT/'business.sqlite3',timeout=3)
    try:
        present={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        db.close()
    with auxiliary() as db:
        assets={x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    return {'SQLite':set(tables)<=present,'本地原件':'files' in assets,'本地检索':'vectors' in assets}
