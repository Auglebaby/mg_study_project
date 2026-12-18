"""Build and verify only in the disposable test instance. Never targets a private or production database."""
from collections import Counter
from demo.fixtures.world_fixture import *
from tests.performance.benchmark import require_trial
def run():
    require_trial()
    if env('WORLD_QA')!='1' or cfg.name!='.env.trial' or env('ENV')!='private':raise SystemExit('需明确选中临时造数库')
    with transaction() as c:
        count=seed_world(c,qa=True)
        assert seed_world(c,qa=True)==0
    with transaction() as c:
        c.execute("""SELECT JSON_UNQUOTE(JSON_EXTRACT(l.data,'$.country')) country,l.state,COUNT(*) n FROM crm_lead l
        JOIN intake_item a ON JSON_UNQUOTE(JSON_EXTRACT(l.data,'$.item'))=a.rid
        JOIN intake_batch b ON JSON_UNQUOTE(JSON_EXTRACT(a.data,'$.batch'))=b.rid
        JOIN crm_follow_up f ON JSON_UNQUOTE(JSON_EXTRACT(f.data,'$.lead'))=l.rid
        WHERE b.refkey=%s GROUP BY country,l.state""",(BATCH,))
        groups=c.fetchall()
        assert len(groups)==24
        for country in TRACKS:
            totals={x['state']:x['n'] for x in groups if x['country']==country}
            assert totals=={'跟进中':25,'签约':15,'流失':10}
            print(country,'50 / 25 / 15 / 10')
        for i,n in ((7,400),(74,400),(65,120),(9,8),(12,8),(13,8)):
            c.execute(f"""SELECT COUNT(*) AS n FROM {tbl(i)}
                WHERE JSON_UNQUOTE(JSON_EXTRACT(data,'$.synthetic'))='true'""")
            assert c.fetchone()['n']==n
        c.execute('SELECT COUNT(*) AS n FROM information_schema.referential_constraints WHERE constraint_schema=DATABASE()')
        assert c.fetchone()['n']==0
        print('PASS added',count,'/ 400 related applicants / 120 formal clients / 8 programmes / 8 events / no FK / idempotent')
if __name__=='__main__':run()
