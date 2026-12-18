from backend.intake import *
ROLES={'guest':'访客','student':'学员','parent':'家长','school':'学校客户','staff':'顾问','care':'辅导老师','manager':'主管','finance':'财务','admin':'管理员'}
EMP={'staff','care','manager','finance','admin'}
LEADS={'staff','manager','admin'}
BOSS={'manager','admin'}
CARE={'care','manager','admin'}
CLIENT={'student','school','parent'}
PRODUCTS=[
 ('国际教育','德国双元制','职业方向、德语与企业岗位匹配','工业机械师 · 机电一体化技术'),
 ('国际教育','新加坡升学','从当前学历出发，规划下一段学习','升学衔接 · 酒店管理 · 航空服务'),
 ('智慧教育','未来学习空间','从学校需求调研到项目验收','实训室 · 教学平台 · 师资培训'),
 ('素质教育','探索与实践','在真实任务中锻炼观察和创造力','研学 · 课后课程 · 科技赛事'),
 ('实体教育','校区成长班','从入学评估到结业，记录每一次进步','线下招生 · 班课 · 成长记录')]
from backend.destinations import TRACKS,CORE,programme
if LOCAL_DEMO:
    for k in TRACKS:
        p=programme(k)
        PRODUCTS.append(tuple(p[f] for f in ('group','title','detail','special')))

def ensure(c,i,key,owner,state,d):
    if not fetch(c,i,ref=key):put(c,i,owner,state,d,key)
def seed():
    with transaction() as c:
        for role,title in ROLES.items():
            ensure(c,1,role,'admin','有效',dict(role=role,title=title))
            if role!='guest' and (env('ENV') not in ('production','preproduction') or role=='admin'):ensure(c,2,role,role,'启用',dict(role=role,title=title,team='学员服务' if role=='care' else '客户咨询' if role=='staff' else title,contact='站内联系',special='国际教育、实体教育' if role=='staff' else '智慧教育、素质教育'))
        if env('ENV')=='production':return
        for name,focus in [('双元制','国际升学与双元培养'),('智能装备','智慧教育与实训设备'),('课后服务','校区与课后课程'),('研学服务','研学活动与行程'),('科技赛事','科技竞赛与报名')]:
            name+='事业部'
            ensure(c,3,name,'admin','有效',{'title':name,'detail':focus})
        for group,name,info,special in PRODUCTS[:5]:ensure(c,12,name,'admin','上架',dict(group=group,title=name,detail=info,special=special))
        if env('ENV') in ('production','preproduction'):return
        for name,detail,scope in [
          ('德国双元制 · 咨询条件','德国双元制需核对年龄 18 至 35 岁与高中毕业或以上学历。德语 A2 可先咨询，企业环节需进一步核对 B1 证明及岗位要求。','公共'),
          ('新加坡 · 学历衔接','新加坡升学按学历分流。初中毕业可了解 2+2 或 2+2+1，高二在读或高中、中职毕业可了解 0.5/1+2。院校需另行确认。','公共'),
          ('缴费怎么确认','仅展示审核生效的分项费用。请由工作人员核验结果，平台不收款。','公共'),
          ('新员工入职','登录工作台，核对通讯录与职责，查看今日待办。首次跟进前请核对联系许可，填写跟进记录并提交日报。','员工'),
          ('境外生活 · 抵达','出发前请核实学校接机安排、住宿入住时间与负责老师的联系方式，抵达后向学校报平安。','学员')]:
            ensure(c,9,name,'admin','已发布',dict(title=name,detail=detail,scope=scope,source='镁学 · 服务指南 1.0',until=''))
def persona(c,u):
    if u.startswith('visitor-'):return 'guest'
    r=fetch(c,2,ref=u)
    require(r and r['state']=='启用','请重新登录',401)
    return r['role']
def allowed(r,roles):require(r in roles,'当前身份没有此权限',403)
def must(c,i,rid,states=None):
    record=fetch(c,i,field({'id':rid},'id',24),lock=True)
    require(record,'记录不存在',404)
    if states:require(record['state'] in states,'状态已变化，请刷新',409)
    return record
def link(c,i,rid,user,role,roles,states=None):
    rec=must(c,i,rid,states);require(rec['owner']==user or role in roles,'无权操作此记录',403);return rec
def outbox(c,name,rid,kind):
    put(c,36,name,'待投递',{'target':rid,'kind':kind},name+':'+rid+':'+kind+':'+uid())
def task(c,u,title,rid,due=None):
    return put(c,25,u,'待办',dict(title=title,target=rid,due=due or day()))
STUDENT_TABLES=(16,17,21,22,30)
def assigned(c,u,r,records):
    if r!='care' or not records:return records
    students={x['owner']:x.get('teacher','care') for x in rows(c,2,limit=None) if x.get('role')=='student'}
    return [x for x in records if x['owner']==u or students.get(x['owner'])==u
            or (x['owner'] not in students and x.get('handler')==u)]

def teacher_access(c,u,r,owner):
    if r!='care':return
    student=fetch(c,2,ref=owner)
    require(student and student['role']=='student' and student['state']=='启用' and
            student.get('teacher','care')==u,'仅可处理本人负责的学员',403)

def recipient(c,role):
    if env('ENV') not in ('production','preproduction'):return role
    return next((x['owner'] for x in rows(c,2,state='启用',limit=None) if x['role']==role and x['owner'] not in ROLES),'admin')
def advisor(c,interest):
    team=[r for r in rows(c,2,state='启用') if r['role']=='staff']
    c.execute(f"SELECT owner,COUNT(*) n FROM {tbl(7)} WHERE state=%s GROUP BY owner",('跟进中',))
    loads={row['owner']:row['n'] for row in c.fetchall()}
    return max(team,key=lambda v:int(interest in v.get('special',''))*5-loads.get(v['owner'],0),default={'owner':'admin' if env('ENV') in ('production','preproduction') else 'manager'})['owner']
def qualify(c,u,r,d):
    rid=d.get('id')
    if rid:
        item=link(c,74,rid,u,r,BOSS,['待复核'])
        require(d.get('confirm') is True,'需要确认研判结果')
        best=item['plans'][0]
        if best.get('offer'):
            from backend.portfolio import current
            current(c,best['offer']['rid'])
        if best.get('publication'):
            require(published_tracks(c).get(best['country'],{}).get('publication')==best['publication'],'项目已更新，请重算',409)
        require(not item['plans'][0].get('unavailable'),'此目的地暂无已审核服务')
        batch=must(c,73,item['batch'])
        change(c,74,item,'已确认')
        c.execute(f"""SELECT 1 FROM {tbl(74)} WHERE owner=%s AND state='待复核'
                      AND JSON_UNQUOTE(JSON_EXTRACT(data,'$.batch'))=%s LIMIT 1""",(item['owner'],item['batch']))
        if not c.fetchone() and batch['state']=='待复核':
            change(c,73,batch,'已复核')
        d={**d,'channel':item['channel'],'interest':item['plans'][0]['title'][:60]}
    number=field(d,'phone',20) if d.get('phone') else ''
    require(not number or re.fullmatch('1[3-9][0-9]{9}',number),'请核对手机号')
    require(d.get('consent') is True,'请确认已获联系许可')
    require(number or r!='guest','请填写手机号')
    interest=field(d,'interest',60);channel=field(d,'channel',40)
    from backend.dialogue import risk,escalate
    urgent=risk(interest+' '+str(d.get('detail','')))
    if urgent:
        escalate(c,u,urgent,uid());return {'message':'已转入专门的人工待办'}
    alias=mask(str(d.get('alias','')).strip()[:32])
    key=firm_uid(number) if number else 'item:'+rid if rid else uid()
    if fetch(c,64,ref=key):return {'message':'已有记录，已跳过重复录入'}
    to=advisor(c,interest)
    p=put(c,64,u,'可认领',{'alias':alias,'title':mask(interest),'channel':mask(channel),'item':rid,'suggest':to,'phone':seal(number),'contact':mask(number),'note':seal(str(d.get('detail',''))[:1000])},key)
    put(c,67,u,'已授权',dict(prospect=p,scope='人工咨询',at=now()),p)
    notify(c,to,'有新的咨询待认领 · '+interest,p)
    task(c,to,'联系新客户 · '+interest,p)
    outbox(c,'CRM',p,'新增咨询')
    return {'message':'已进入顾问待办','id':p}
def sales(c,u,r,op,d):
    rid=d.get('id')
    if op=='prospect':return qualify(c,u,r,d)
    if op=='withdraw':
        x=link(c,64,rid,u,r,set());permit=fetch(c,67,ref=rid,lock=True)
        change(c,67,permit,'已撤回');change(c,64,x,'已撤回',{'phone':'','contact':'','note':''})
        lead=fetch(c,7,ref=rid,lock=True)
        if lead:change(c,7,lead,d={'contact':'','callable':False})
        return
    allowed(r,LEADS)
    if op=='claim':
        p=must(c,64,rid,['可认领']);change(c,64,p,'已认领')
        put(c,66,u,'有效',{'prospect':rid},rid)
        k=put(c,7,u,'跟进中',{key:p[key] for key in ['title','channel','contact','item','alias']}|{'prospect':rid,'callable':True},rid)
        notify(c,p['owner'],'已有顾问接手你的咨询',k)
        return {'id':k}
    lead=link(c,7,rid,u,r,BOSS,['跟进中'])
    if op=='contact':
        p=must(c,64,lead['prospect'],['已认领'])
        require(fetch(c,67,ref=p['rid'])['state']=='已授权' and p['phone'],'暂无联系许可或号码',403)
        audit(c,u,'查看授权号码',rid)
        return {'message':reveal(p['phone']) or '无手机号'}
    if op=='follow':
        detail=mask(field(d,'detail',1200))
        put(c,8,u,'已记录',dict(lead=rid,detail=detail))
        change(c,7,lead,d={'last':detail})
        if d.get('due'):task(c,u,'再次联系 · '+lead['title'],rid,when(d))
    elif op=='leadedit':
        change(c,7,lead,d={'title':mask(field(d,'title',60))})
    elif op=='finish':
        status=field(d,'status');require(status in ['签约','流失','已归档'],'结论无效')
        change(c,7,lead,status,{'reason':mask(field(d,'detail')),'closed':day()})
        if status=='签约':
            put(c,65,lead['owner'],'正式',dict(lead=rid,title=lead['title'],origin=lead['prospect']),rid)
        put(c,71,lead['owner'],status,dict(lead=rid,channel=lead['channel'],won=status=='签约'),rid)
        outbox(c,'CRM',rid,status)
def when(d,k='due'):
    try:return dt.date.fromisoformat(field(d,k,10)).isoformat()
    except ValueError:raise HTTPException(422,'请核对日期')
def student(c,d):
    s=field(d,'student',60)
    require(persona(c,s)=='student','请核对学员账号')
    return s
from backend.intents import complaint,mood_signal,daily

def service(c,u,r,op,d):
    rid=d.get('id')
    if op in ('leave','complaint','mood','daily','task'):
        allowed(r,{'student'} if op in ('leave','mood') else EMP if op in ('daily','task') else EMP|CLIENT)
        i={'leave':17,'complaint':21,'mood':19,'daily':23,'task':25}[op]
        if i==21 and d.get('student'):require(r!='admin','管理员不能代交学生反馈',403)
        info={'detail':mask(field(d,'detail',1800)),'title':mask(str(d.get('title') or {'leave':'请假','complaint':'意见反馈','mood':'心情记录','daily':'工作日报','task':'工作提醒'}[op])[:80])}
        from backend.insights import support,category
        if i==19:
            label=support(info['detail'])
            info.update(tag=label,score=mood_signal(info['detail']))
            profile=fetch(c,18,ref=u,lock=True)
            signal={'score':info['score'],'latest':label,'count':(profile or {}).get('count',0)+1,'day':day()}
            if profile:change(c,18,profile,d=signal)
            else:put(c,18,u,'仅关怀',signal,u)
        if i==21:info.update(category=category(info['detail']),summary=complaint(info['detail']))
        if i==23:info.update(team=fetch(c,2,ref=u)['team'],sections=daily(info['detail']))
        if i==17:info['teacher']=fetch(c,2,ref=u).get('teacher','care')
        if i in (17,25):info['due']=when(d)
        owner=student(c,d) if i==21 and r in EMP and d.get('student') else u
        if i==21 and d.get('student'):
            allowed(r,CARE);teacher_access(c,u,r,owner)
        if i==21:info['handler']=fetch(c,2,ref=owner).get('teacher') or recipient(c,'care')
        x=put(c,i,owner,{17:'待审批',21:'待处理',19:'已记录',23:'草稿',25:'待办'}[i],info)
        if i in (17,21):
            teacher=info.get('teacher') or fetch(c,2,ref=owner).get('teacher') or recipient(c,'care')
            notify(c,teacher,'有新的'+info['title'],x);task(c,teacher,info['title'],x);outbox(c,'OA',x,op)
        if i in (17,19,21) and r not in EMP:
            from backend.dialogue import risk,escalate
            danger=risk(info['detail'])
            if danger:escalate(c,u,danger,uid())
        return {'id':x}
    if op=='approve':
        allowed(r,CARE);x=must(c,17,rid,['待审批'])
        teacher_access(c,u,r,x['owner'])
        require(r in BOSS or x.get('teacher','care')==u,'请由对应辅导老师审批',403)
        state=field(d,'status');require(state in ('批准','驳回'),'审批结论无效')
        change(c,17,x,state,dict(reply=mask(field(d,'detail'))));notify(c,x['owner'],'请假已'+state,rid);outbox(c,'OA',rid,state)
    elif op=='reply':
        allowed(r,CARE);x=must(c,21,rid,['待处理','处理中','重新打开'])
        require(assigned(c,u,r,[x]),'此反馈不在权限内',403)
        state=field(d,'status');require(state in ['处理中','待评价'],'处理状态无效')
        change(c,21,x,state,{'reply':mask(field(d,'detail',1200)),'handler':u,'first':x.get('first',round((now()-x['created']).total_seconds()/3600,2))});notify(c,x['owner'],('您的'+x.get('category','服务')+'投诉已解决，请核对回复并评价。' if state=='待评价' else '您的投诉已由老师跟进。'),rid)
    elif op=='rate':
        x=link(c,21,rid,u,r,set(),['待评价'])
        star=field(d,'star');require(star in list('12345'),'请给出 1 到 5 分')
        change(c,21,x,'已结案' if int(star)>2 else '重新打开',dict(star=int(star)))
        if int(star)<=2:notify(c,recipient(c,'care'),'低分反馈待复核',rid)
    elif op in ('edit','remove'):
        name=field(d,'kind');require(name in ['daily','complaint','grade'],'类别错误')
        i={'daily':23,'complaint':21,'grade':16}[name]
        if i==16:allowed(r,CARE)
        x=link(c,i,rid,u,r,CARE if i==16 else BOSS if i==21 else set(),['草稿','待处理','已发布'])
        if i==16:teacher_access(c,u,r,x['owner'])
        if op=='remove':change(c,i,x,'已归档')
        else:
            updated=mask(field(d,'detail',1800));extra={}
            if i==23:extra['sections']=daily(updated)
            if i==21:
                from backend.insights import category
                extra=dict(summary=complaint(updated),category=category(updated))
            change(c,i,x,d={'detail':updated,**extra})
        if i==16:notify(c,x['owner'],'成绩记录有变更',rid)
    elif op=='submit':
        x=link(c,23,rid,u,r,set(),['草稿']);change(c,23,x,'已提交',{'submitted':now()});notify(c,recipient(c,'manager'),'新日报待查阅',rid);outbox(c,'OA',rid,'日报')
    elif op in ('grade','progress','deadline'):
        allowed(r,CARE);who=student(c,d);teacher_access(c,u,r,who)
        info=dict(title=mask(field(d,'title')),detail=mask(field(d,'detail')))
        if op=='deadline':info['due']=when(d)
        x=put(c,{'grade':16,'progress':22,'deadline':30}[op],who,'已发布',info)
        if op=='deadline':task(c,who,info['title'],x,info['due'])
        notify(c,who,'学业更新 · '+info['title'],x);outbox(c,'SIS',x,op)
        return {'id':x}
    elif op=='close':
        name=field(d,'kind');require(name in ['notice','task','alert','handoff'],'类型无效')
        i={'notice':31,'task':25,'alert':20,'handoff':75}[name]
        x=link(c,i,rid,u,r,BOSS if i in [20,75] else set(),['未读','待办','待介入','处理中'])
        state='已读' if i==31 else '已完成'
        if i in (20,75):
            detail=mask(field(d,'detail'))
            state='处理中' if x['state']=='待介入' else '已完成'
            notify(c,x['subject'],'人工服务 · '+detail,rid)
            change(c,i,x,state,{'reply':detail})
            if i==20:
                ticket=fetch(c,75,x['case'],lock=True)
                change(c,75,ticket,state,{'reply':detail})
        else:change(c,i,x,state)
    else:raise HTTPException(404,'无此操作')
