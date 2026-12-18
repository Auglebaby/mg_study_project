"""Rehearse the MySQL backup using an empty throwaway container. No host database access."""
from backend.storage import env,cfg
from tests.performance.benchmark import require_trial
import hashlib,subprocess,time,secrets,sys,re
def command(args,data=None):
    result=subprocess.run(args,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=140)
    if result.returncode:raise RuntimeError('Docker operation failed · '+args[1]+' / '+str(result.returncode))
    return result.stdout
def run():
    require_trial()
    if len(sys.argv)!=2 or not re.fullmatch('mx6[45]_[a-z0-9_]+',sys.argv[1]) or cfg.name!='.env.trial':
        raise SystemExit('须指定本次临时测试栈')
    cmd=['docker','compose','--project-name',sys.argv[1],'--env-file',str(cfg),'-f','deploy/qa-compose.yaml']
    source=command(cmd+['ps','-q','database']).decode().strip()
    if not re.fullmatch('[a-f0-9]{12,64}',source):raise RuntimeError('找不到唯一测试容器')
    dest='mx64_restore_'+secrets.token_hex(5)
    def mysql(instance,query,data=None):
        return command(['docker','exec','-i',instance,'sh','-ec','export MYSQL_PWD="$MYSQL_PASSWORD"; '+query],data)
    dump='mysqldump -u "$MYSQL_USER" --single-transaction --skip-comments --skip-add-drop-table --skip-lock-tables --skip-add-locks --no-tablespaces --set-gtid-purged=OFF --order-by-primary --hex-blob "$MYSQL_DATABASE"'
    sql='mysql --default-character-set=utf8mb4 -u "$MYSQL_USER" "$MYSQL_DATABASE"'
    from backend.storage import transaction,rows,day,put
    from ops.vault65 import rebuild,active_index
    with transaction() as c:
        empty=not any(not x.get('until') or x['until']>=day() for x in rows(c,9,state='已发布',limit=None))
    if empty:
        previous=active_index()
        try:rebuild()
        except ValueError as exc:
            if str(exc)!='no current documents':raise
        else:raise AssertionError('empty index switched')
        assert previous==active_index()
        print('PASS empty rebuild did not replace the active index')
        with transaction() as c:
            put(c,9,'admin','已发布',dict(title='索引恢复演练',scope='员工',detail='隔离库临时验收条目',source='本机演练',until=day(1)))
    data=mysql(source,dump)
    from ops.vault65 import archive,restore,rebuild,rollback,Fernet,InvalidToken,active_index,uid
    key=Fernet.generate_key()
    sealed=archive(data,key)
    for payload,secret in [(sealed,Fernet.generate_key()),(sealed[:-12]+b'X'*12,key)]:
        try:restore(payload,secret,'mx-restore-'+uid())
        except InvalidToken:pass
        else:raise AssertionError('must reject invalid backups')
    decoded,n=restore(sealed,key,'mx-restore-'+uid())
    assert data==decoded and n>0
    data=decoded
    print('PASS encrypted archive, wrong key, tamper, independent MinIO restore',n,'files')
    name=active_index()
    count=rebuild()
    assert active_index()!=name
    rollback()
    assert active_index()==name
    print('PASS Weaviate rebuild, recall, rollback',count,'published records')
    if data.count(b'CREATE TABLE ')!=75:raise RuntimeError('预期75张表')
    command(cmd+['run','--pull','never','--no-deps','--rm','-d','--name',dest,'database'])
    try:
        for i in range(90):
            try:
                mysql(dest,sql,b'SELECT 1;')
                break
            except RuntimeError:time.sleep(1)
        else:raise TimeoutError('恢复库未就绪')
        t=time.perf_counter()
        mysql(dest,sql,data)
        restored=mysql(dest,dump)
        columns=b"SELECT TABLE_NAME, COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT, CHARACTER_SET_NAME, COLLATION_NAME, EXTRA FROM information_schema.columns WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME,ORDINAL_POSITION;"
        meta=mysql(source,sql,columns)
        if meta!=mysql(dest,sql,columns):raise RuntimeError('字段、字符集或排序规则不一致')
        def canonical(raw):
            return b'\n'.join(line.replace(b' CHARACTER SET utf8mb4',b'') if line.startswith(b'  `') else line for line in raw.split(b'\n'))
        if canonical(data)!=canonical(restored):
            for a,b in zip(canonical(data).splitlines(),canonical(restored).splitlines()):
                if a!=b and a.startswith(b'  `'):print(a[:100],b[:100]);break
            raise RuntimeError('恢复后的数据或结构不一致')
        print('PASS effective column metadata identical, DDL charset declarations normalized, data rows byte-identical')
        print('PASS MySQL logical restore to isolated instance, 75 tables, %d bytes, restore + verify %.2fs, SHA256 %s'%(len(data),time.perf_counter()-t,hashlib.sha256(canonical(restored)).hexdigest()))
    finally:command(['docker','stop',dest])
if __name__=='__main__':run()
