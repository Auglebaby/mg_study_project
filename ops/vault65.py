"""Offline maintenance. Stop writers first. No overwrite of production data."""
from backend.intake import *
from cryptography.fernet import InvalidToken
import argparse,subprocess,sys,tempfile

def attachments():
    with transaction() as c:
        records=rows(c,73,limit=None)+[f for app in rows(c,40,limit=None) for f in app.get('files',[])]
        return [(x['object'],x['checksum']) for x in records if x.get('object')]

def archive(data,key):
    if data.count(b'CREATE TABLE ')!=len(tables):raise ValueError('wrong schema')
    files={}
    for name,checksum in attachments():
        b=getfile(name)
        if digest(BOX.decrypt(b))!=checksum:raise ValueError('attachment checksum')
        files[name]=base64.b64encode(b).decode()
    body=dict(version=1,sql=base64.b64encode(data).decode(),checksum=digest(data),files=files,sign=digest(env('SIGN')))
    return Fernet(key).encrypt(js(body).encode())

def restore(content,key,destination):
    body=json.loads(Fernet(key).decrypt(content))
    data=base64.b64decode(body['sql'],validate=True)
    if body['version']!=1 or body['checksum']!=digest(data) or body['sign']!=digest(env('SIGN')):raise ValueError('wrong environment or digest')
    if not re.fullmatch('mx-restore-[a-z0-9]{8,24}',destination) or blobs.bucket_exists(destination):raise ValueError('new recovery bucket required')
    blobs.make_bucket(destination)
    for name,encoded in body['files'].items():
        b=base64.b64decode(encoded,validate=True)
        BOX.decrypt(b)
        blobs.put_object(destination,name,io.BytesIO(b),len(b),content_type='application/octet-stream')
        obj=blobs.get_object(destination,name)
        try:
            if digest(obj.read())!=digest(b):raise ValueError('object storage verification failed')
        finally:obj.close();obj.release_conn()
    return data,len(body['files'])

def switch(active,old):
    index_pointer.parent.mkdir(exist_ok=True,parents=True)
    tmp=index_pointer.with_suffix('.'+uid())
    tmp.write_text(js(dict(active=active,previous=old)),'utf8')
    tmp.replace(index_pointer)

def rebuild():
    if LOCAL_DEMO:raise ValueError('private services only')
    old=active_index()
    name='MxEvidence'+uid()
    with transaction() as c:
        docs=[x for x in rows(c,9,state='已发布',limit=None) if not x.get('until') or x['until']>=day()]
    if not docs:raise ValueError('no current documents')
    vector('schema',{'class':name,'vectorizer':'none','properties':[{'name':'docid','dataType':['text']}]})
    for x in docs:
        vector('objects',{'class':name,'id':str(uuid.uuid4()),'properties':{'docid':x['rid']},'vector':embed(x['title']+' '+x['detail'])})
    q='{Aggregate{'+name+'{meta{count}}}}'
    count=vector('graphql',{'query':q})['data']['Aggregate'][name][0]['meta']['count']
    if count!=len(docs):raise ValueError('index incomplete')
    switch(name,old)
    try:
        if not recall(docs[0]['title']):raise ValueError('recall failed')
    except Exception:
        switch(old,name)
        raise
    return count

def rollback():
    current=active_index()
    old=json.loads(index_pointer.read_text('utf8'))['previous']
    if not re.fullmatch('MxEvidence(?:[0-9a-f]{24})?',old) or vector('schema/'+old).get('class')!=old:raise ValueError('previous collection unavailable')
    switch(old,current)

DUMP='mysqldump -u "$MYSQL_USER" --single-transaction --skip-comments --skip-add-drop-table --skip-lock-tables --skip-add-locks --no-tablespaces --set-gtid-purged=OFF --order-by-primary --hex-blob "$MYSQL_DATABASE"'
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['pack','stage','rebuild','rollback'])
    parser.add_argument('--key',type=Path)
    parser.add_argument('--file',type=Path)
    parser.add_argument('--sql',type=Path)
    args=parser.parse_args()
    if LOCAL_DEMO:raise SystemExit('private services only')
    if args.action=='rebuild':print('rebuilt',rebuild());return
    if args.action=='rollback':rollback();return
    if not args.key or not args.file:parser.error('supply a separate key file and archive')
    key=args.key.read_bytes().strip()
    if args.action=='pack':
        cmd=['docker','compose','--env-file',str(cfg),'--project-name','mxedu_v65_private','-f','deploy/compose.yaml','exec','-T','database','sh','-ec','export MYSQL_PWD="$MYSQL_PASSWORD"; '+DUMP]
        data=subprocess.run(cmd,check=True,stdout=subprocess.PIPE).stdout
        encrypted=archive(data,key)
        with args.file.open('xb') as f:f.write(encrypted)
    else:
        if not args.sql or args.sql.exists():parser.error('supply a fresh staging SQL file')
        destination='mx-restore-'+uid()
        sql,count=restore(args.file.read_bytes(),key,destination)
        with args.sql.open('xb') as f:f.write(sql)
        print('Restored to independent bucket',destination,count,'files. Import staged SQL into an empty separate database.')
if __name__=='__main__':main()
