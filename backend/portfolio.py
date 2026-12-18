"""Versioned, reviewed admissions offerings and consent-bound applications."""
from backend.business import *
from backend.destinations import CORE,TRACKS,destinations
STAGES=['材料准备','材料审核','已递交','已录取','签证办理','已完成']
FIELDS='rid country school major term materials backgrounds fees currency source until version title'.split()

def save_picture(value):
    from PIL import Image,ImageOps
    content=decode(value)
    require(len(content)<=3*1024*1024,'院校图片不能超过 3 MB')
    try:
        with Image.open(io.BytesIO(content),formats=['JPEG','PNG','WEBP']) as pic:
            require(0<pic.width*pic.height<=12000000 and not getattr(pic,'is_animated',False),'请上传不超过 1200 万像素的静态图片')
            pic.thumbnail((1120,740))
            clean=ImageOps.exif_transpose(pic).convert('RGB')
            clean.info.clear()
            out=io.BytesIO()
            clean.save(out,format='JPEG',quality=84)
    except (Image.DecompressionBombError,OSError,ValueError,SyntaxError):
        raise HTTPException(422,'图片损坏或格式不支持，请使用 JPG、PNG 或 WebP')
    key='school/'+uid()+'.jpg'
    savefile(key,out.getvalue())
    return key


def picture(c,rid,r):
    x=fetch(c,12,rid=rid)
    require(x and x.get('series') and x.get('picture') and
            (r in LEADS or x['state']=='上架' and x['until']>=day()),'图片不可用',404)
    return getfile(x['picture'])


def snap(x):
    payload={k:x[k] for k in FIELDS}
    if x.get('picture'):payload['photo']='/school-image/'+x['rid']
    return payload
def current(c,rid):
    p=must(c,12,rid,['上架'])
    require(p.get('series') and p['until']>=day(),'项目已失效',409)
    return snap(p)

def catalogue(c,u,r):
    records=[x for x in rows(c,12,limit=None) if x.get('series')]
    return dict(countries=list(CORE)+list(TRACKS),offers=[snap(x) for x in records if x['state']=='上架' and x['until']>=day()],
                records=[{**{k:v for k,v in x.items() if k!='picture'},**snap(x)} for x in records] if r in LEADS else [])

def terms(d,k):
    values=list(dict.fromkeys(s.strip() for s in re.split('[,，、；;\n]',field(d,k,500)) if s.strip()))
    require(0<len(values)<=20 and all(len(s)<=50 for s in values),'清单请填写 1 至 20 项，每项不超过 50 字')
    return values

def offer(c,u,r,op,d):
    if op=='offer_create':
        allowed(r,LEADS)
        prior=None
        if d.get('original'):
            prior=current(c,field(d,'original',48))
            require(d.get('picture'),'请选择院校图片')
            d={**prior,'picture':d['picture'],'materials':'，'.join(prior['materials']),
               'backgrounds':'，'.join(prior['backgrounds']),
               'fees':'\n'.join(f['item']+'：'+f['amount'] for f in prior['fees'])}
        country=field(d,'country',16);school=field(d,'school',40);major=field(d,'major',40);term=field(d,'term',20)
        require(country in {*CORE,*TRACKS},'未知国家')
        currency=field(d,'currency',3);until=when(d,'until')
        require(re.fullmatch('[A-Z]{3}',currency) and until>=day(),'请核对币种及有效期')
        fees=[]
        for part in terms(d,'fees'):
            pieces=re.fullmatch(r'([^:：]{1,24})[:：]([0-9]{1,8}(?:\.[0-9]{1,2})?)',part)
            require(pieces and pieces[1] not in [f['item'] for f in fees],'费用请分行填写，例 学费：1200.00，各项名称须唯一')
            fees.append(dict(item=pieces[1],amount=pieces[2]))
        source=field(d,'source',200);materials=terms(d,'materials');backgrounds=terms(d,'backgrounds')
        from backend.dialogue import BLOCK
        content=js([school,major,term,materials,backgrounds,source,[f['item'] for f in fees]])
        require(not re.search(BLOCK,content,re.I) and mask(content)==content and not any(k.strip() in content for k in env('BLOCKLIST').split('|') if k.strip()),'内容需清理后再提交')
        series=digest(js([country,school,major,term]))
        control=fetch(c,4,ref=series,lock=True)
        version=control['latest']+1 if control else 1
        if control:
            if prior:require(control.get('active')==prior['rid'],'原版本已更新，请刷新',409)
            require(not control.get('pending'),'同一项目尚有待审版本',409)
            change(c,4,control,d=dict(latest=version,pending=True))
        else:put(c,4,u,'版本',dict(latest=1,pending=True),series)
        data=dict(country=country,school=school,major=major,term=term,series=series,version=version,group='国际教育',special=major,
                  title=country+' · '+school+' · '+major+' · '+term,detail='、'.join(backgrounds),backgrounds=backgrounds,materials=materials,fees=fees,currency=currency,source=source,until=until)
        if d.get('picture'):data['picture']=save_picture(field(d,'picture',4194304))
        return dict(id=put(c,12,u,'待复核',data,series+':'+str(version)))
    allowed(r,BOSS)
    x=must(c,12,d.get('id'),['待复核','上架'])
    require(x.get('series'),'请使用对应的项目发布入口')
    control=fetch(c,4,ref=x['series'],lock=True)
    status=field(d,'status')
    if x['state']=='上架':
        require(status=='下架','状态已更新',409)
        change(c,12,x,status,dict(withdrawnBy=u))
    else:
        require(x['owner']!=u,'须另一人审核',403)
        require(status in ('上架','驳回'),'请选择审核结果')
        info=dict(pending=False)
        if status=='上架':
            require(x['until']>=day(),'项目已过期')
            if control.get('active'):
                old=must(c,12,control['active'])
                if old['state']=='上架':change(c,12,old,'历史')
            info.update(active=x['rid'])
        change(c,4,control,d=info)
        change(c,12,x,status,dict(reviewer=u,reviewed=now()))
    audit(c,u,'项目'+status,x['rid'])

def matched(p,raw):
    found=destinations(raw)
    require(not found or p['country'] in found,'请核对材料和项目国家')
    hit=any(b in raw for b in p['backgrounds'])
    return [dict(title=p['title'],special=p['major'],country=p['country'],offer=p,
        dimensions={'学历关键词':100 if hit else None,'意向专业':100 if p['major'] in raw else None},
        score=60*int(hit)+40*int(p['major'] in raw),status='关键词匹配，须人工复核' if hit else '待核对学历',
        plus='申请材料 · '+'、'.join(p['materials']),minus='仅反映关键词匹配，不代表录取概率',
        checks=[p['source'],'版本 '+str(p['version'])+' · 有效至 '+p['until']]+[f['item']+' '+f['amount']+' '+p['currency'] for f in p['fees']])]

def responsible(c,x,u,r):
    if r in BOSS:return True
    if r=='care':return fetch(c,2,ref=x['owner']).get('teacher','care')==u
    return r=='student' and x['owner']==u

def shared(c,u):
    return [x for x in rows(c,34,u,'有效',limit=None) if x.get('scope')=='家长' and x['until']>=day()]

def applications(c,u,r):
    allowed(r,CARE|{'student','parent'})
    results=[]
    if r=='parent':
        for grant in shared(c,u):
            x=fetch(c,40,rid=grant['application'])
            if x and x['owner']==grant['student'] and persona(c,x['owner'])=='student':
                results.append(dict(title=x['title'],state=x['state'],until=grant['until'],date=x['updated']))
        return dict(items=results)
    grants=rows(c,34,state='有效',limit=None) if r=='student' else []
    for x in rows(c,40,u if r=='student' else None,limit=None):
        if not x.get('offer') or not responsible(c,x,u,r):continue
        files=[{k:f[k] for k in ('rid','name','version','index','date')} for f in x['files']]
        shares=[dict(rid=g['rid'],parent=g['owner'],until=g['until']) for g in grants if g.get('application')==x['rid'] and g['until']>=day()]
        results.append(dict(x,files=files,shares=shares))
    return dict(items=results,stages=STAGES,offers=catalogue(c,u,r)['offers'] if r=='student' else [])

def application(c,u,r,op,d):
    allowed(r,CARE|{'student'})
    if op in ('apply_start','apply_upload','apply_share','apply_revoke'):allowed(r,{'student'})
    if op=='apply_start':
        p=current(c,d.get('id'))
        require(not fetch(c,40,ref=u+':'+p['rid']),'已经申请过此版本',409)
        key=put(c,40,u,STAGES[0],dict(title=p['title'],offer=p,files=[],history=[]),u+':'+p['rid'])
        return dict(id=key)
    x=must(c,40,d.get('id'))
    require(responsible(c,x,u,r),'无申请权限',403)
    if op=='apply_download':
        f=next((f for f in x['files'] if f['rid']==d.get('fileId')),None)
        require(f,'没有这份文件',404)
        b=BOX.decrypt(getfile(f['object']))
        require(digest(b)==f['checksum'],'原件校验失败',503)
        audit(c,u,'下载申请材料',f['rid'])
        return dict(name=f['name'],base64=base64.b64encode(b).decode())
    if op in ('apply_share','apply_revoke'):
        allowed(r,{'student'})
        if op=='apply_share':
            parent=field(d,'parent',28);until=when(d,'until')
            require(persona(c,parent)=='parent' and day()<=until<=day(90) and d.get('consent') is True,'需本人同意，最长期限 90 天')
            require(not any(g['application']==x['rid'] for g in shared(c,parent)),'已经授权',409)
            return dict(id=put(c,34,parent,'有效',dict(scope='家长',application=x['rid'],student=u,until=until)))
        g=must(c,34,d.get('grant'),['有效'])
        require(g.get('application')==x['rid'] and g.get('student')==u,'授权不匹配',403)
        change(c,34,g,'撤销')
        return
    require(str(x['revision'])==str(d.get('revision')),'请刷新最新申请',409)
    stage=STAGES.index(x['state']);materials=x['offer']['materials']
    teacher=fetch(c,2,ref=x['owner']).get('teacher','care')
    if op=='apply_upload':
        allowed(r,{'student'});require(stage==0,'已送审，不能修改材料',409)
        idx=str(d.get('index'));require(idx in map(str,range(len(materials))),'清单项不存在')
        idx=int(idx)
        version=1+sum(f['index']==idx for f in x['files'])
        require(version<=20,'同一项最多 20 个版本')
        name=field(d,'name',100);ext=name.split('.')[-1].lower()
        require(ext in ('txt','pdf','jpg','jpeg','png') and '.' in name,'仅支持 PDF、图片或 TXT')
        b=decode(d.get('base64'))
        if ext=='txt':require(plain(b).strip(),'材料为空')
        elif ext=='pdf':
            require(b.startswith(b'%PDF-') and b'%%EOF' in b[-1024:],'PDF 不完整')
            try:require(1<=len(PdfReader(io.BytesIO(b)).pages)<=100,'页数不符')
            except Exception:raise HTTPException(422,'无法读取 PDF')
        else:
            try:
                from PIL import Image
                with Image.open(io.BytesIO(b)) as im:
                    require(im.format==('PNG' if ext=='png' else 'JPEG') and im.width*im.height<=16000000,'图片不符');im.verify()
            except Exception:raise HTTPException(422,'无法读取图片')
        require(not any(f['index']==idx and f['checksum']==digest(b) for f in x['files']),'相同材料已上传',409)
        key='application/'+uid()
        f=dict(index=idx,version=version,date=day(),object=key,checksum=digest(b),rid=uid(),name=f'material-{idx+1}-v{version}.'+ext)
        savefile(key,BOX.encrypt(b))
        change(c,40,x,d=dict(files=x['files']+[f]))
        return dict(id=f['rid'])
    if stage==0:
        allowed(r,{'student'})
        current(c,x['offer']['rid'])
        require(len({f['index'] for f in x['files']})==len(materials),'请先补齐全部材料')
        target=teacher
    else:
        allowed(r,CARE);target=x['owner']
    status=field(d,'status')
    require(stage+1<len(STAGES) and (status==STAGES[stage+1] or stage==1 and status==STAGES[0]),'无法跳过步骤',409)
    history=x['history']+[dict(date=day(),status=status,by=u,detail=mask(field(d,'detail',200)))]
    change(c,40,x,status,dict(history=history))
    notify(c,target,'院校申请 · '+status,x['rid'])
    outbox(c,'SIS',x['rid'],status)
