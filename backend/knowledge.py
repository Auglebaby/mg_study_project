"""Private local draft import, never publishes or calls a model/external OCR."""
from backend.intake import *
import argparse
def clean(t):
    t=unicodedata.normalize('NFKC',t)
    keep=[]
    for line in t.splitlines():
        if re.search(r'账号|银行|收款|开户|支付码|汇款|保证.{0,6}(就业|升学)|保录取|百分之百|\d[\d \-]{8,}|@',line):continue
        keep.append(mask(line.strip()))
    return '\n'.join(x for x in keep if x)
def ingest(root,commit):
    count=0
    with transaction() as c:
        for name in ['公司信息','公司业务','留学政策','新人指南','境外生活']:
            folder=root/name
            if not folder.is_dir():continue
            for f in folder.rglob('*'):
                if not f.is_file() or f.name.startswith('~') or root not in f.resolve().parents:continue
                ext=f.suffix[1:].lower()
                if ext not in ['txt','md','docx','xlsx','tsv','csv','pdf']:continue
                data=f.read_bytes()
                require(len(data)<12*1024*1024,'请先拆分超大文件')
                items=extract(ext,data)
                chunks=0
                for pos,text in items:
                    text=clean(text)
                    for j in range(0,len(text),550):
                        fragment=text[j:j+610]
                        if len(fragment.strip())<5:continue
                        source=mask(f.name)+' · '+mask(pos)+' · '+str(j//550+1)
                        key=digest(name+source+fragment)
                        if fetch(c,9,ref=key):continue
                        scope={'新人指南':'员工','境外生活':'学员'}.get(name,'公共')
                        if commit:
                            put(c,9,'admin','待审核',dict(title=name+' · '+mask(f.stem)[:60],detail=fragment,scope=scope,source=source,until=day(30)),key)
                        chunks+=1
                print(name,ext,'草稿片段',chunks);count+=chunks
        if commit:audit(c,'admin','导入待审核材料',str(count))
    return count
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('root',type=Path);cli.add_argument('--commit',action='store_true')
    options=cli.parse_args()
    os.environ['MX_OCR']=''
    print('已写入草稿' if options.commit else '预览，不写入',ingest(options.root.resolve(),options.commit))

