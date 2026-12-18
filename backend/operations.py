from backend.business import *
STEPS={
 '国际教育':[('材料受理',40),('申请递交',22),('签证进度',22),('行前确认',22)],
 '智慧教育':[('需求确认',42),('实训室配置',61),('交付里程碑',49),('资产交接',63),('客户验收',50)],
 '素质教育':[('建立研学团',56),('确认行程',57),('现场签到',62),('研学结项',49)],
 '科技赛事':[('报名参赛',58),('队员确认',59),('评审结果',60)],
 '实体教育':[('招生登记',45),('开班',51),('分班',52),('排课',53),('考勤',54),('结业',55)]}
def operate(c,u,r,op,d):
    rid=d.get('id')
    if op=='activity':
        allowed(r,LEADS)
        cap=field(d,'cap',4);require(cap.isdecimal() and 0<int(cap)<=5000,'名额应在 1 至 5000 之间')
        due=when(d);require(due>=day(),'活动日期已过')
        time=field(d,'time',5) if d.get('time') else '待确认'
        require(time=='待确认' or re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',time),'活动时间无效')
        location=mask(field(d,'location',100)) if d.get('location') else '详见活动说明'
        image=field(d,'image',20) if 'image' in d else 'open'
        require(image in ('open','lecture','lab'),'请选择活动宣传图')
        return {'id':put(c,13,u,'开放',dict(title=mask(field(d,'title')),due=due,detail=mask(field(d,'detail')),cap=int(cap),joined=0,time=time,location=location,mode='站内报名',image=image))}
    if op=='book':
        allowed(r,CLIENT);a=must(c,13,rid,['开放'])
        require(a['joined']<a['cap'] and a['due']>=day(),'报名已结束或满员',409)
        x=put(c,14,u,'已报名',dict(title=a['title'],due=a['due'],event=rid),rid+u)
        change(c,13,a,d={'joined':a['joined']+1});notify(c,u,'报名成功 · '+a['title'],x)
        return {'id':x}
    if op=='cancel':
        x=link(c,14,rid,u,r,set(),['已报名']);a=must(c,13,x['event'])
        change(c,14,x,'已取消');change(c,13,a,d={'joined':max(a['joined']-1,0)})
        c.execute('UPDATE event_registration SET refkey=NULL WHERE rid=%s',(rid,));return
    if op=='order':
        allowed(r,CLIENT|(LEADS-{'admin'}));group=field(d,'group')
        require(group in STEPS,'未知业务')
        who=field(d,'student') if r in LEADS else u
        require(persona(c,who) in CLIENT,'请核对办理账号')
        x=put(c,44,who,'办理中',dict(title=mask(field(d,'title')),group=group,teacher=fetch(c,2,ref=who).get('teacher') or ('care' if persona(c,who)=='student' else ''),handler=u if r=='staff' else recipient(c,'staff'),step=0,history=[],next=STEPS[group][0][0]))
        task(c,recipient(c,'staff'),'办理 · '+group,x);notify(c,who,'已受理 · '+group,x)
        return {'id':x}
    if op=='advance':
        order=must(c,44,rid,['办理中']);idx=order['step'];steps=STEPS[order['group']]
        name,i=steps[idx]
        if i==50:require(u==order['owner'],'需要由客户本人确认验收',403)
        else:
            allowed(r,LEADS|CARE)
            require(r in BOSS or order.get('handler',u)==u or (r=='care' and fetch(c,2,ref=order['owner']).get('teacher','care')==u and order.get('teacher')==u),'仅指派经办人可推进',403)
        require(d.get('step')==idx,'进度已变化',409)
        info={'title':name,'order':rid,'detail':mask(field(d,'detail')),'date':day()}
        if i in (53,54,57,62):info['due']=when(d)
        if i in (54,62):require(info['due']<=day(),'不能提前签到')
        if i==54:
            require(info['due']==order['history'][-1]['due'],'请按课表日期登记考勤')
        put(c,i,order['owner'],'已发布',info,rid+':'+str(idx))
        idx+=1;done=idx==len(steps)
        change(c,44,order,'已完成' if done else '办理中',dict(step=idx,next='已完成' if done else steps[idx][0],history=order['history']+[info]))
        notify(c,order['owner'],'办理更新 · '+name,rid)
        outbox(c,'SIS' if i in (22,53,54,55) else 'ERP' if order['group']=='智慧教育' else 'OA',rid,name)
        return
    if op=='fee':
        allowed(r,{'finance','admin'});o=must(c,44,rid);amt=field(d,'amount')
        require(re.fullmatch(r'[0-9]{1,8}(\.[0-9]{1,2})?',amt),'请核对金额')
        until=when(d);require(until>=day(),'费用已失效')
        return {'id':put(c,46,o['owner'],'待审核',dict(order=rid,title=mask(field(d,'title')),amount=amt,currency=field(d,'currency',8),year=field(d,'year',24),due=until,author=u))}
    if op=='publishfee':
        allowed(r,BOSS);x=must(c,46,rid,['待审核']);require(x['author']!=u and x['due']>=day(),'需另一人审核且处于有效期',403)
        change(c,46,x,'已审核')
        info={k:x[k] for k in ('order','title','amount','currency','year','due')}
        return {'id':put(c,47,x['owner'],'待核验',info,rid)}
    if op=='verifyfee':
        allowed(r,{'finance','admin'});x=must(c,47,rid,['待核验'])
        state=field(d,'status');require(state in ('核验通过','需复核'),'核验结果错误')
        put(c,48,u,state,{'fee':rid,'date':day()})
        change(c,47,x,state if state=='核验通过' else '待核验',{'result':state})
        notify(c,x['owner'],'分项费用核验 · '+state,rid)
        return
    raise HTTPException(404,'未知办理操作')

def period(records,start,end):
    return [x for x in records if start<=str(x['created'])[:10]<=end]
def report(c,u,r,d):
    allowed(r,BOSS)
    kind=d.get('kind','综合报告')
    spans={'综合报告':None,'客户经营分析':None,'员工日报':1,'员工周报':7,'学生关怀周报':7,'投诉处理周报':7}
    require(isinstance(kind,str) and kind in spans,'请选择已有报告模板')
    end=when(d,'end');start=when(d,'start')
    require('1002-01-01'<=start<='9999-12-30' and '1002-01-01'<=end<='9999-12-30','日期超出支持范围')
    if spans[kind]:
        start=(dt.date.fromisoformat(end)-dt.timedelta(days=spans[kind]-1)).isoformat()
    n=(dt.date.fromisoformat(end)-dt.date.fromisoformat(start)).days+1
    require(1<=n<=366,'统计周期须在 1 至 366 天之间')
    def shift(t):return (dt.date.fromisoformat(t)-dt.timedelta(days=n)).isoformat()
    everything=kind=='综合报告'
    needs_sales=everything or kind=='客户经营分析'
    needs_work=everything or kind in ('员工日报','员工周报')
    needs_feedback=everything or kind=='投诉处理周报'
    needs_mood=everything or kind=='学生关怀周报'
    def between(i,states=None):return range_rows(c,i,start,end,states)
    def lead_range(left,right):
        return [x for x in range_rows(c,7,left,right) if x['state']!='已归档'] if needs_sales else []
    leads=lead_range(start,end);prev=lead_range(shift(start),shift(end))
    def counts(seq,cutoff=end):
        win=sum(x['state']=='签约' and x.get('closed','')<=cutoff for x in seq)
        lost=sum(x['state']=='流失' and x.get('closed','')<=cutoff for x in seq)
        return [len(seq),win,lost,('%.1f%%'%(100*win/len(seq))) if seq else '—']
    def lastyear(text):
        v=dt.date.fromisoformat(text)
        try:return v.replace(year=v.year-1).isoformat()
        except ValueError:return v.replace(year=v.year-1,day=28).isoformat()
    base=counts(leads);old=counts(prev,shift(end));year=counts(lead_range(lastyear(start),lastyear(end)),lastyear(end))
    line=[['来源或负责人','新增','签约','流失','签约率'],['本期',*base],['上期',*old],['上年同期',*year],['环比增减',*[base[i]-old[i] for i in range(3)],'—'],['同比增减',*[base[i]-year[i] for i in range(3)],'—']]
    for fieldname,group in [('channel','渠道'),('owner','顾问')]:
        buckets={}
        for lead in leads:buckets.setdefault(lead[fieldname],[]).append(lead)
        for v in sorted(buckets):
            line.append([group+' · '+v,*counts(buckets[v])])
    work=between(23,['已提交']) if needs_work else []
    complaints=[x for x in between(21) if x['state']!='已归档'] if needs_feedback else []
    mood=between(19) if needs_mood else []
    pop=len({x['owner'] for x in mood})
    num_follows=0
    if needs_work:
        c.execute(f'SELECT COUNT(*) n FROM {tbl(8)} WHERE created >= %s AND created < %s',(start,dt.date.fromisoformat(end)+dt.timedelta(days=1)))
        num_follows=c.fetchone()['n']
    stats=[['工作与服务','数量'],['提交日报',len(work)],['跟进记录',num_follows],['反馈总数',len(complaints)],['已结案',sum(x['state']=='已结案' for x in complaints)],['关怀覆盖',pop if pop>=5 else '少于 5 人，隐藏'],['心情记录',len(mood) if pop>=5 else '隐藏']]
    for name in sorted({x['owner'] for x in work}):stats.append(['日报 · '+name,sum(x['owner']==name for x in work)])
    for state in sorted({x['state'] for x in complaints}):stats.append(['反馈 · '+state,sum(x['state']==state for x in complaints)])
    for date in sorted({str(x['created'])[:10] for x in work}):stats.append([date+' 日报',sum(str(x['created'])[:10]==date for x in work)])
    summary='本期尚无新增线索。' if not leads else f'本期新增 {len(leads)} 条，签约率 {base[3]}。仍在跟进 {len(leads)-base[1]-base[2]} 条。'+('请优先复核流失原因。' if base[2]>base[1] else '建议先联系到期未跟进的客户。')
    from backend.insights import pipeline
    extra=pipeline(c,leads,work,complaints,mood,start,end,n,needs_feedback)
    sections=[line,stats]+extra
    facts=[line[:4],stats[:5],extra[0],extra[2]]
    if kind=='客户经营分析':
        sections=[line,extra[0]]
        facts=[line[:4],extra[0]]
    elif kind in ('员工日报','员工周报'):
        daily=[['工作汇总','数量'],stats[1],stats[2]]+[v for v in stats[7:] if '日报' in v[0]]
        pending=sum(x[-1]!='未标注' for x in extra[1][1:])
        sections=[daily,extra[1]]
        facts=[daily[:3],['待核对风险',pending]]
        summary=f'提交日报 {len(work)} 份，涉及 {len(set(x["owner"] for x in work))} 位员工。其中 {pending} 份提到进度或协作风险。'
    elif kind=='学生关怀周报':
        sections=[[['关怀概况','结果'],stats[5],stats[6]],extra[4]]
        summary='仅汇总自愿记录。单项不足 5 人时隐藏，不能据此判断个人状况。'
    elif kind=='投诉处理周报':
        sections=[[['受理概况','数量'],stats[3],stats[4]],extra[2],extra[3]]
        facts=sections[:2]
        summary=f'本期受理 {len(complaints)} 件，已结案 {stats[4][1]} 件，超过 48 小时未解决 {extra[2][3][1]} 件。'
    if env('MODELS') and kind!='学生关怀周报':
        from backend.dialogue import model
        summary=model(c,'报告',u,'仅根据汇总为'+kind+'写两句跟进建议。',facts) or summary
    info=dict(title=kind+' · '+start+' 至 '+end,kind=kind,start=start,end=end,sections=sections,detail=summary)
    info['rid']=put(c,26,u,'已生成',info)
    return info
def tune(c,u,r,d):
    allowed(r,BOSS)
    if d.get('id'):
        x=must(c,70,d['id'],['待审核','历史'])
        for old in rows(c,70,state='生效'):change(c,70,old,'历史')
        change(c,70,x,'生效');return
    keys=('学历','年龄或路径','语言或专业','本人意向')
    # One snapshot, at most 32 result groups. No resume text crosses this join.
    expressions=[f"""IF(JSON_EXTRACT(a.data,'$.plans[0].dimensions."{key}"')=100,1,0) AS d{i}""" for i,key in enumerate(keys)]
    c.execute(f"""SELECT l.state, {','.join(expressions)}, COUNT(*) AS n
        FROM {tbl(7)} l JOIN {tbl(74)} a
        ON a.rid=CAST(JSON_UNQUOTE(JSON_EXTRACT(l.data,'$.item')) AS CHAR CHARACTER SET ascii)
        WHERE l.state IN ('签约','流失') AND COALESCE(JSON_UNQUOTE(JSON_EXTRACT(a.data,'$.version')),'') <> 'world-v1' GROUP BY l.state,d0,d1,d2,d3""")
    groups=c.fetchall()
    total=sum(row['n'] for row in groups)
    require(total>=30,'至少需要 30 条有研判记录的签约或流失样本，沿用当前权重',409)
    def rate(group):return (sum(row['n'] for row in group if row['state']=='签约')+2)/(sum(row['n'] for row in group)+4)
    v=[]
    for i,b in enumerate([40,30,20,10]):
        a=[x for x in groups if x['d'+str(i)]];b2=[x for x in groups if not x['d'+str(i)]]
        size=sum(row['n'] for row in a)
        v.append(b+max(-3,min(3,round((rate(a)-rate(b2))*10))) if min(size,total-size)>=5 else b)
    w=[round(t*100/sum(v)) for t in v];w[0]+=100-sum(w)
    put(c,70,u,'待审核',{'weights':w,'title':str(total)+' 条样本 · '+' / '.join(map(str,w))})
