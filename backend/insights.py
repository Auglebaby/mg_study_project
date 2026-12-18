from backend.business import *
from collections import Counter
from backend.destinations import TRACKS
def themes(t,labels,default):
    return next((key for key,p in labels if re.search(p,t)),default)
def support(t):
    return themes(t,[('学业压力','考[试研]|学业|成绩|挂科|论文|作业'),('异地适应','异国|文化|不适应|语言障碍'),('陪伴需求','想家|孤独|独处|孤单'),('希望倾诉','压力|失眠|难过|焦虑|烦躁'),('积极体验','开心|愉快|高兴|顺利')],'一般记录')
def category(t):
    return themes(t,[('申请与签证','签证|院校|材料|申请'),('教学服务','成绩|教室|上课|课程|老师'),('生活服务','宿舍|住宿|接机|食堂'),('费用问题','退款|退费|收费|付款')],'其他服务')
def pipeline(c,leads,work,complaints,mood,start,end,n,needs_feedback=True):
    before=(dt.date.fromisoformat(start)-dt.timedelta(days=n)).isoformat()
    previous=0
    if needs_feedback:
        c.execute(f'SELECT COUNT(*) n FROM {tbl(21)} WHERE created>=%s AND created<%s AND state<>%s',(before,start,'已归档'))
        previous=c.fetchone()['n']
    losses=Counter();paths=Counter();groups=Counter()
    touched=set()
    samples=[]
    if leads:
        # A follow-up can only be created after its lead.
        first=min(x['created'] for x in leads)
        c.execute(f"""SELECT DISTINCT JSON_UNQUOTE(JSON_EXTRACT(data,'$.lead')) AS id
            FROM {tbl(8)} WHERE created >= %s AND created < %s""",(first,dt.date.fromisoformat(end)+dt.timedelta(days=1)))
        touched={x['id'] for x in c.fetchall()}
    stale=0
    channels={}
    topics=['德国','新加坡',*TRACKS,'智慧','实体','研学','赛事','校区']
    stamp=now()
    for x in leads:
        phase=x['state'] if x.get('closed',end)<=end else '跟进中'
        if phase=='签约':paths['已跟进后签约' if x['rid'] in touched else '未记录跟进即签约']+=1
        if phase=='流失':
            losses[themes(x.get('reason',''),[('预算','贵|费用|预算|价格'),('时机','暂缓|时间|延期'),('其他选择','其他|竞品|对比'),('不再联系','联系不上|拒绝')],'待回访核实')]+=1
        if phase=='跟进中' and (stamp-x['updated']).days>=7:stale+=1
        topic=next((p for p in topics if p in x['title']),'其他')
        groups[topic]+=1
        channel=x.get('channel') or '未知渠道'
        if channel not in channels:channels[channel]=mask(channel)
        samples.append((channels[channel],topic,'有跟进' if x['rid'] in touched else '无跟进',int(phase=='签约')))
    conversion=[['转化路径与回访','条数'],['跟进中超过 7 天无更新',stale]]
    for title,counts in [('咨询方向',groups),('签约路径',paths),('流失记录',losses)]:
        conversion.extend([[title+' · '+k,v] for k,v in counts.most_common()])
    from backend.segments import segments
    from backend.intents import daily,mood_signal
    for channel,topic,action,total,wins in segments(samples):
        conversion.append([f'客群中心 · {channel} / {topic} / {action}',f'{total} 人 · 签约 {wins} 人 · {wins/total:.1%}'])
    wins=Counter(x[:3] for x in samples if x[3])
    if wins:
        common,count=wins.most_common(1)[0]
        conversion.append(['签约客户最常见组合',' / '.join(common)+f' · {count} 人，按签约频次统计'])
    if stale:conversion.append(['回访优先项','逐条核对联系许可和上次跟进结果，补排下一次回访'])
    if losses:
        reason=losses.most_common(1)[0][0]
        conversion.append(['主要流失原因 · '+reason,{'预算':'提供分项费用与不同方案对比','时机':'征得同意后设定下次回访时间','其他选择':'客观核对同类项目的条件和限制','不再联系':'核对撤回授权并停止触达'}.get(reason,'向负责人核实具体原因')])
    digest=[['工作摘要','提交日','负责人','部门','进展','关键产出','后续计划','风险提示']]
    for w in work:
        text=mask(w['detail'])
        sections=daily(text)
        digest.append(['日报',str(w['created'])[:10],w['owner'],w.get('team','—'),*[sections.get(k,'未标注')[:160] for k in ('进展','产出','计划','风险')]])
    times=[];unresolved=0;ratings=[];tags=Counter();follow=[['反馈跟进','分类','状态','首次响应小时','评分']]
    for x in complaints:
        label=x.get('category','其他服务');tags[label]+=1
        if x.get('star'):ratings.append(x['star'])
        if x.get('first') is not None:times.append(float(x['first']))
        if x['state'] not in ['已结案','待评价'] and (now()-x['created']).total_seconds()>172800:unresolved+=1
        follow.append([x['rid'][-6:],label,x['state'],x.get('first','—'),x.get('star','—')])
    agg=[['服务质量','指标'],['上期反馈',previous],['环比增减',len(complaints)-previous],['超过 48 小时未解决',unresolved],['平均首次响应小时',round(sum(times)/len(times),2) if times else '—'],['平均评分',round(sum(ratings)/len(ratings),1) if ratings else '—']]+[[k,v] for k,v in tags.most_common()]
    if needs_feedback:
        def prior(value):
            d=dt.date.fromisoformat(value)
            try:return d.replace(year=d.year-1).isoformat()
            except ValueError:return d.replace(year=d.year-1,day=28).isoformat()
        year=sum(x['state']!='已归档' for x in range_rows(c,21,prior(start),prior(end)))
        agg.extend([['上年同期反馈',year],['同比增减',len(complaints)-year]])
        agg.extend([['状态 · '+k,v] for k,v in Counter(x['state'] for x in complaints).most_common()])
    periods={}
    if len({x['owner'] for x in mood})>=5:
        for x in rows(c,30,state='已发布',limit=None):
            date=x.get('due','')
            if start<=date<=end:
                label=themes(x.get('title',''),[('考试周','考试|期末|考核'),('假期','假期|放假|寒假|暑假')],'')
                if label:periods.setdefault(label,set()).add(x['owner'])
    well=[['关怀趋势','人数','支持建议']]
    for label,suggestion in [('学业压力','安排备考答疑和时间管理支持'),('异地适应','跨文化交流与校园向导'),('陪伴需求','提供自愿参加的同伴活动'),('希望倾诉','开放一对一倾听预约'),('积极体验','邀请自愿分享适应经验')]:
        people={x['owner'] for x in mood if x.get('tag')==label}
        if len(people)>=5:well.append([label,len(people),suggestion])
    for date in sorted({str(x['created'])[:10] for x in mood}):
        population={x['owner'] for x in mood if str(x['created'])[:10]==date}
        if len(population)>=5:
            scores=[x.get('score') or mood_signal(x.get('detail','')) for x in mood if str(x['created'])[:10]==date]
            period='、'.join(k for k,owners in periods.items() if len(owners)>=5) or '常规周'
            well.append([date+' 自愿记录',len(population),f'{period} · 表达积极度均值 {sum(scores)/len(scores):.1f}/5，仅作支持参考'])
    if len(well)==1:well.append(['分组不足 5 人','隐藏','仅推送通用关怀资源'])
    return [conversion,digest,agg,follow,well]
def sync_external(c,u,r,d):
    allowed(r,CARE|{'student'})
    source=field(d,'source')
    require(source in ['SIS','CRM'],'暂不支持该来源')
    if r=='student':require(d.get('student',u)==u,'仅能同步本人记录',403)
    who=u if r=='student' else student(c,d)
    teacher_access(c,u,r,who)
    res=remote(source,{'op':'pull','student':who,'kind':'deadline' if source=='SIS' else 'progress'})
    require(isinstance(res,dict),'外部响应格式异常')
    items=res.get('items')
    require(isinstance(items,list) and len(items)<=100,'外部记录格式或数量异常')
    count=0
    for item in items:
        require(isinstance(item,dict),'外部记录格式异常')
        require(item.get('student')==who,'外部记录归属不符',409)
        key=digest(js([source,who,field(item,'externalId',120)]))
        table=30 if source=='SIS' else 22
        info=dict(title=mask(field(item,'title')),detail=mask(field(item,'detail')))
        if table==30:info['due']=when(item)
        old=fetch(c,table,ref=key,lock=True)
        if old and all(old.get(k)==v for k,v in info.items()):continue
        if old:change(c,table,old,d=info);rid=old['rid']
        else:rid=put(c,table,who,'已发布',info,key)
        if table==30:
            t=fetch(c,25,ref=key,lock=True)
            data={'title':info['title'],'target':rid,'due':info['due']}
            if t:change(c,25,t,'待办',data)
            else:put(c,25,who,'待办',data,key)
        notify(c,who,'外部进度更新 · '+info['title'],rid);count+=1
    return {'message':f'已同步 {count} 项'}
