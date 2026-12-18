"""Compare end-to-end SQL reads on an isolated synthetic cohort."""
from backend.pipeline65 import *
from tests.performance.benchmark import require_trial,summarize
import time
class Counter:
    def __init__(self,c):self.c=c;self.n=0
    def execute(self,*args):self.n+=1;return self.c.execute(*args)
    def __getattr__(self,name):return getattr(self.c,name)

def run():
    require_trial()
    assert env('WORLD_QA')=='1' and cfg.name=='.env.trial'
    with transaction() as c:
        for kind,i in PARTS.items():
            page=1;seen=[]
            while True:
                x=crm(c,'admin','admin',page,'',kind)
                seen.extend(r['rid'] for r in x[kind])
                if len(seen)>=x['totals'][kind]:break
                page+=1;assert page<100
            assert len(seen)==len(set(seen))==x['totals'][kind]
            print('PASS',kind,len(seen),'pages',page)
        snap=refresh(c,'admin')
        assert sum(x['total'] for x in snap['items'])==sum(1 for x in rows(c,7,limit=None) if not x.get('synthetic') and x['state'] in ('签约','流失','跟进中'))
        print('PASS synthetic exclusion')
    def measure(label,fn):
        times=[]
        for _ in range(30):
            start=time.perf_counter()
            with transaction() as c:
                counter=Counter(c)
                result=fn(counter)
            times.append((time.perf_counter()-start)*1000)
        s=sorted(times)
        print(label,'P95 ms',round(s[28],3),'SQL',counter.n)
    measure('full refresh',lambda c:refresh(c,'admin'))
    measure('read snapshot',lambda c:snapshot(c,'admin','admin',False))
    measure('CRM page 6',lambda c:crm(c,'admin','admin',6,'','leads'))
if __name__=='__main__':run()
