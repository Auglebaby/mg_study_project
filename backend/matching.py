import re,unicodedata
OPTIONS=[
 ('机电一体化技术','机电|电气|电工|电控系统调试'),
 ('工业机械师','机械|装配|金属加工|设备组装'),
 ('精密加工与数控技术','数控|CNC|模具|精密加工'),
 ('自动化技术','自动化|PLC|工业机器人'),
 ('汽车机电一体化（乘用车）','汽修|发动机|乘用车|汽车维修'),
 ('电动汽车与高压系统','电动汽车|新能源|动力电池|充电桩|电驱'),
 ('车身与车辆制造技术','车身|涂装|车辆制造'),
 ('建筑工程与项目管理','施工|建筑工程|工程管理'),
 ('建筑设备与能源技术','暖通|楼宇|HVAC|节能改造'),
 ('金属构造与焊接技术','焊接|钢结构|金属构造'),
 ('应用软件开发','软件|编程|开发|PYTHON|JAVA|数据库|计算机'),
 ('IT系统集成与网络安全','网安|网络安全|系统集成|服务器|网络架构'),
 ('综合护理与健康管理','护理|急救|健康管理|护士'),
 ('老年康养与康复治疗','康养|老年|康复|养老'),
 ('酒店与餐饮管理','酒店|餐饮|宴会|前厅'),
 ('航空地勤与物流管理','地勤|航空|物流|空乘')]
def direction(text):
    normalized=unicodedata.normalize('NFKC',text)
    def rank(entry):
        name,pattern=entry
        return (int(unicodedata.normalize('NFKC',name) in normalized),sum(len(x) for x in set(re.findall(pattern,text,re.I))))
    match=max(OPTIONS,key=rank)
    return match[0] if any(rank(match)) else '专业待访谈'

def enrich(text,age,edu,de,sg,lang):
    de['special']=direction(text)
    de['checks']=['企业面试前核实 B1 及以上证明' if lang not in ('B1','B2','C1','C2') else '核验德语证书有效性']
    for term,label in [('动手|实操|维修|装配','实践经历'),('逻辑|算法|编程','逻辑训练'),('升学|就业|工作|深造','职业目标'),('家庭支持|预算|资助','家庭支持与预算'),('海外|出国|独立生活','跨文化适应准备')]:
        de['checks'].append(label+('已提及' if re.search(term,text) else '待访谈'))
    sg['checks']=['入学笔试、面试及语言要求需向院校核实','预算与生活费需另行确认']
    if edu=='初中毕业' and age is not None and not 14<=age<=16:sg['checks'].append('偏离常见 14–16 岁区间，人工核实学籍')
    if edu in ('高二在读','高中毕业','中职毕业','中专毕业'):
        sg['plus']='0.5/1+2 或 0.5/1+2+1'
        if age is not None and not 16<=age<=19:sg['checks'].append('偏离常见 16–19 岁区间，人工核实学籍')
        if edu in ('中职毕业','中专毕业') and age and age>=17:sg['plus']+='，另可核对酒店 6+6 或航空 9+6'
    if edu in ('大专毕业','本科毕业'):sg['plus']='一年制'+sg['plus']
    for item in (sg,de):
        if age is None:item['checks'].append('年龄缺失或矛盾，需核对')
        if re.search(r'不考虑|不想去|排除',text) and re.search(r'(?:不考虑|不想去|排除).{0,2}'+item['title'][:2],text):
            item['status']='与本人意向不符'
            item['dimensions']['本人意向']=0
