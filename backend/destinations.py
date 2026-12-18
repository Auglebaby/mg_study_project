"""Country catalogue. The extra programmes are fictional, never admissions rules."""
import re
CORE={'德国':'德国双元制','新加坡':'新加坡升学'}
TRACKS={
    '英国':('英语','数据科学','金融科技','创意写作'),
    '美国':('英语','计算机科学','生物统计','交互设计'),
    '加拿大':('英语或法语','环境科学','软件工程','供应链管理'),
    '澳大利亚':('英语','公共卫生','土木工程','海洋科学'),
    '日本':('日语或英语','机器人技术','动画设计','材料工程'),
    '法国':('法语或英语','时尚管理','视觉传达','国际商务'),
    '韩国':('韩语或英语','数字媒体','电子工程','文化产业'),
    '新西兰':('英语','食品科学','农业科技','旅游管理')
}
ALIASES={'澳洲':'澳大利亚','纽西兰':'新西兰','英伦':'英国','双元制':'德国'}
def destinations(text):
    matches=[]
    for token in (*CORE,*TRACKS,*ALIASES):
        for hit in re.finditer(token,text):
            if re.search(r'(?:不想去|不考虑|不去|排除|不要|放弃|不选|不想申请)(?:去)?$',text[:hit.start()]):continue
            code=ALIASES.get(token,token)
            matches.append((hit.start(),code))
    return list(dict.fromkeys(k for _,k in sorted(matches)))

def title(country):
    return CORE.get(country,country+'留学规划')

def programme(country):
    language,*majors=TRACKS[country]
    return dict(country=country,group='国际教育',title=title(country),detail=f'本科与硕士探索 · {language}',special=' · '.join(majors),synthetic=True)

def description(country):
    p=programme(country)
    return f"【模拟项目】{country} · {p['detail']}。方向有{p['special']}。请准备学历、成绩单、授课语言和意向专业，具体要求须按院校及入学季核实。"

def select_plans(text,edu,old,plan,allow_samples,approved):
    chosen=destinations(text)
    fresh=[k for k in chosen if k in TRACKS]
    if not fresh:
        return sorted(old,key=lambda p:(p['status']=='可咨询',p['score']),reverse=True)
    result=[]
    for k in chosen:
        if k in CORE:
            result.extend(p for p in old if p['title']==title(k))
            continue
        language,*majors=TRACKS[k]
        found=next((a for a in majors if a in text),'')
        if not allow_samples and k in approved:
            item=approved[k]
            major=next((m for m in item['majors'] if m in text),'')
            link=plan(title(k),major or item['special'],[100 if edu in item['backgrounds'] else None,None,100 if major else None,100],
                item['detail'],'须核对项目入学条件和材料','可咨询' if edu in item['backgrounds'] else '待核对学历')
            result.append(dict(link,checks=[item['source'],'有效期至 '+item['until']],country=k,publication=item['publication']))
            continue
        if not allow_samples:
            result.append(dict(plan(title(k),'尚未开放',[None,None,None,100],'请联系顾问核实','无已审核的项目或录取条件','待核实'),score=0,unavailable=True))
            continue
        target={'高中毕业':'本科','本科毕业':'硕士'}.get(edu)
        wish=next((x for x in ('硕士','本科') if re.search(r'(?:申请|目标|计划读|想读|攻读|读)'+x,text)),None)
        conflict=target and wish and target!=wish
        pathway='路径待核实' if not target or conflict else target+'探索'
        checks=['核实目标院校及专业先修课程','确认授课语言与成绩证明','核对入学季和预算']
        link=plan(title(k),found or ' / '.join(majors),
            [100 if target else None,0 if conflict else 100 if target else None,100 if found else None,100],
            pathway+' · '+language+'方向','虚构项目，不代表录取资格或签证政策',
            '模拟 · 学历与目标待复核' if conflict else '模拟 · 补充学历' if not target else '模拟 · 可咨询')
        result.append(dict(link,checks=checks,synthetic=True,country=k))
    return result
