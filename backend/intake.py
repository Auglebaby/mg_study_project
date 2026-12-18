"""Extract isolated candidates, retain provenance, apply hard rules before ranking."""
from backend.storage import *
import base64, csv, zipfile, unicodedata
from cryptography.fernet import Fernet
from defusedxml.ElementTree import fromstring
from pypdf import PdfReader
from openpyxl import load_workbook
from PIL import Image
BOX=Fernet(base64.urlsafe_b64encode(hashlib.sha256(('attachment:'+env('SIGN')).encode()).digest()))
def seal(s):return BOX.encrypt(s.encode()).decode()
def reveal(s):return BOX.decrypt(s.encode()).decode()
def decode(s):
    try:b=base64.b64decode(s,validate=True)
    except Exception:raise HTTPException(422,'文件编码不完整')
    require(0<len(b)<=6*1024*1024,'文件请控制在 6 MB 以内')
    return b
def plain(b):
    require(b'\x00' not in b,'文本含二进制数据，请检查文件格式')
    for enc in ('utf-8-sig','gb18030'):
        try:return b.decode(enc)
        except UnicodeDecodeError:pass
    raise HTTPException(422,'请将文本另存为 UTF-8')
def sheet(it,title):
    head=None;out=[]
    for i,row in enumerate(it,1):
        require(i<=501 and len(row)<=80,'每张表最多 500 行数据、80 列')
        row=[str(x if x is not None else '').strip() for x in row]
        if not any(row):continue
        if head is None:
            head=row;continue
        line='，'.join((head[j] if j<len(head) else '')+'：'+x for j,x in enumerate(row) if x)
        out.append((f'{title} · 第 {i} 行',line))
    return out
def extract(ext,b):
    if ext in ('txt','md'):
        return [('文本 '+str(i+1),v.strip()) for i,v in enumerate(re.split(r'(?m)^---+\s*$',plain(b))) if v.strip()]
    if ext in ('csv','tsv'):return sheet(csv.reader(io.StringIO(plain(b)),delimiter=',' if ext=='csv' else '\t'),ext)
    out=[]
    if ext in ('docx','xlsx'):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            files=z.infolist()
            require(len(files)<1200 and sum(x.file_size for x in files)<32*1024*1024 and not any('vbaproject' in x.filename.lower() for x in files),'请移除宏或缩小压缩文档')
            if ext=='docx':
                t=fromstring(z.read('word/document.xml'))
                return [('Word 正文','\n'.join(''.join(n.text or '' for n in p.findall('.//{*}t')) for p in t.findall('.//{*}p')))]
        book=load_workbook(io.BytesIO(b),read_only=True,data_only=True,keep_links=False)
        try:
            for w in book:
                if w.sheet_state=='visible':
                    require((w.max_column or 0)<=80 and (w.max_row or 0)<=501,'请按 500 人、80 列以内分批')
                    out.extend(sheet(w.values,w.title))
        finally:book.close()
        return out
    if ext=='pdf':
        pdf=PdfReader(io.BytesIO(b))
        require(not pdf.is_encrypted and 0<len(pdf.pages)<=30,'请使用已解密、最多 30 页的 PDF')
        pages=[p.extract_text() or '' for p in pdf.pages]
        scanned=False
        if LOCAL_DEMO and env('OCR'):
            for i,page in enumerate(pdf.pages):
                if len(pages[i].strip())>=4 or not len(page.images):continue
                require(len(page.images)<=8,'请将复杂扫描件拆分后上传')
                img=max(page.images,key=lambda im:len(im.data or b''))
                require(img.data and len(img.data)<=6000000,'扫描页过大，请压缩或拆分上传')
                ext2='png' if img.data.startswith(b'\x89PNG') else 'jpg'
                pages[i]=extract(ext2,img.data)[0][1]
                scanned=True
        text='\n'.join(f'〔第{i+1}页〕'+s for i,s in enumerate(pages))
        if scanned:return [('PDF · OCR · 请复核',text)]
        if len(re.sub(r'〔第\d+页〕|\s','',text))>=4:return [('PDF · 共 '+str(len(pdf.pages))+' 页',text)]
        require(not LOCAL_DEMO,'未找到可识别文字或扫描页，请上传图片或粘贴文字')
    elif ext in ('png','jpg','jpeg'):
        im=Image.open(io.BytesIO(b));require(im.width*im.height<=16000000,'图片尺寸过大');im.verify()
    else:raise HTTPException(422,'请使用 PDF、DOCX、XLSX、CSV、TSV、TXT、MD、JPG 或 PNG')
    require(env('OCR'),'扫描件或图片需要配置私有 OCR，可改用可复制的 PDF 或粘贴文字',503)
    return [('OCR · 请复核',field(remote('OCR',{'format':ext,'base64':base64.b64encode(b).decode()},30),'text',60000))]
def parse(d):
    ext=Path(field(d,'name',240)).suffix[1:].lower() if d.get('base64') else 'txt'
    b=decode(d['base64']) if d.get('base64') else field(d,'text',60000).encode()
    try:items=extract(ext,b)
    except HTTPException:raise
    except Exception:raise HTTPException(422,'文件损坏、格式不符或无法读取，请检查原文件')
    require(0<len(items)<=500 and sum(len(t) for _,t in items)<=500000,'请检查表头与数据行，或按 500 人、50 万字以内分批')
    return ext,b,items
def published_tracks(c):
    from backend.destinations import TRACKS
    if LOCAL_DEMO:return {}
    return {x['country']:x for x in rows(c,12,state='上架',limit=None)
            if not x.get('series') and x.get('country') in TRACKS and x.get('until','')>=day() and not x.get('synthetic')}

def assessment(raw,weights=None,*,allow_samples=LOCAL_DEMO,approved=None):
    s=unicodedata.normalize('NFKC',raw)
    s=re.sub(r'\s+','',s)
    s=re.sub('中技|技校|技工学校|技工院校|职业高中|职高|职业技术学校|中等职业学校','中职',s)
    s=s.replace('专科毕业','大专毕业').replace('中职学生','中职在读').replace('大大专毕业','大专毕业')
    s=re.sub(r'中职(?!在读|毕业|未毕业|肄业)','中职在读',s)
    weights=weights or [40,30,20,10]
    found=set(int(a or b) for a,b in re.findall(r'年龄[:为]?(\d{1,2})(?!\d)|(?<!\d)(\d{1,2})周?岁',s))
    age=next(iter(found)) if len(found)==1 else None
    edu=next((x for x in ['本科毕业','大专毕业','中职在读','中专在读','高中在读','高二在读','高中毕业','中职毕业','中专毕业','初中毕业','本科','大专','高中','初中'] if x in s),'')
    grad=edu in ['高中毕业','中职毕业','中专毕业','大专毕业','本科毕业']
    lang=next((x for x in ['C2','C1','B2','B1','A2','A1'] if re.search(r'(德语[:等级为]*|德文)'+x,s.upper())),'')
    def has(p):return bool(re.search(p,s))
    mech=has('电气|电工|自动化|机电')
    tech=mech or has('机械|装配|汽修')
    major='机电一体化技术' if mech else '工业机械师' if tech else '专业待访谈'
    path={'初中毕业':'2+2 或 2+2+1','高二在读':'0.5/1+2','高中毕业':'0.5/1+2','中职毕业':'0.5/1+2','中专毕业':'0.5/1+2','大专毕业':'专升本','本科毕业':'本升硕'}.get(edu)
    vocational=edu in ('中职在读','中专在读')
    if vocational and age and age>=17:path='酒店 6+6 或航空 9+6'
    sgmajor='酒店管理' if has('酒店|旅游') else '航空服务' if has('航空|空乘') else '专业待访谈'
    def plan(name,special,dim,pro,con,block):
        pct=sum(w for w,x in zip(weights,dim) if x==100)
        return {'title':name,'special':special,'dimensions':dict(zip(['学历','年龄或路径','语言或专业','本人意向'],dim)),'score':pct,'status':block or '可咨询','plus':pro,'minus':con}
    deblock='年龄不符' if age is not None and not 18<=age<=35 else '学历待满足' if edu in ('初中毕业','中职在读','中专在读','高二在读','高中在读') else '需补年龄或学历' if not grad or not age else '先补德语' if lang=='A1' else '德语待核实' if not lang else ''
    de=plan('德国双元制',major,[100 if grad else 0 if edu else None,100 if age and 18<=age<=35 else 0 if age else None,100 if lang and lang!='A1' else 0 if lang else None,100 if has('德国|双元') else None],'企业实践结合职业教育','A2 可先咨询，企业环节需核 B1 证明、岗位及合同',deblock)
    sg=plan('新加坡升学',sgmajor,[100 if path or vocational else None,100 if path else 0 if vocational and age else None,100 if sgmajor!='专业待访谈' else None,100 if has('新加坡') else None],path or '按学历确定路径','需复核学校授权、入学要求、费用和衔接条件','' if path else '在读中职须满 17 岁' if vocational else '需核对学籍和毕业情况')
    from backend.matching import enrich
    enrich(s,age,edu,de,sg,lang)
    for result in (de,sg):
        result['score']=sum(w for w,x in zip(weights,result['dimensions'].values()) if x==100)
    from backend.destinations import select_plans
    return select_plans(s,edu,[de,sg],plan,allow_samples,approved or {})
def intake(c,user,role,d):
    ext,b,items=parse(d)
    approved=published_tracks(c)
    choice=d.get('destination','')
    offer=None
    if d.get('offer'):
        from backend.portfolio import current,matched
        offer=current(c,d['offer'])
        require(len(items)==1 and choice in ('','按材料识别',offer['country']),'请按单份材料核对意向国家')
    elif choice and choice!='按材料识别':
        from backend.destinations import TRACKS,CORE,destinations
        require(isinstance(choice,str) and choice in (set(CORE)|set(TRACKS) if LOCAL_DEMO else set(CORE)|set(approved)),'目的地不可选')
        require(len(items)==1,'批量表格请按每行材料识别目的地')
        require(not destinations(items[0][1]) or choice in destinations(items[0][1]),'材料与选择的目的地冲突，请核对')
        items=[(source,'意向国家：'+choice+'，'+text) for source,text in items]
    require(role in ('staff','manager','admin') or len(items)==1,'自助评估仅支持本人的一份材料')
    version=rows(c,70,state='生效',limit=1)
    w=version[0]['weights'] if version else None
    batch=None;items_sql=[];history_sql=[]
    if role!='guest':
        require(d.get('consent') is True,'请先确认有权使用这份材料')
        key='intake/'+uid()
        encrypted=BOX.encrypt(b)
        batch=put(c,73,user,'待复核',{'object':key,'format':ext,'count':len(items),'checksum':digest(b),'expires':day(30)})
        audit(c,user,'上传研判',batch)
    out=[]
    for i,(source,raw) in enumerate(items,1):
        require(raw.strip(),'未读到可用文字')
        info={'source':mask(source),'batch':batch,'plans':matched(offer,raw) if offer else assessment(raw,w,approved=approved),'version':version[0]['rid'] if version else '2026.12','number':i}
        if batch:
            item=uid();stamp=now()
            data={**info,'raw':seal(raw),'channel':mask(str(d.get('channel','自主咨询'))[:50]),'subject':user if role in ('student','parent','school') else ''}
            items_sql.append((item,user,'待复核',js(data),stamp,stamp))
            history_sql.append((uid(),user,'待复核',js({**info,'item':item}),stamp,stamp))
            info['rid']=item
        out.append(info)
    if batch:
        insert_many(c,74,items_sql)
        insert_many(c,37,history_sql)
        savefile(key,encrypted)
    compact=batch and d.get('brief') is True
    return {'items':out[:20] if compact else out,'batch':batch,'count':len(out),'more':bool(compact and len(out)>20)}
