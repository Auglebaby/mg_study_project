"""Small local text classifier. Intent predictions never grant access or perform writes."""
import re,math
from collections import Counter

CUSTOMER={'机构':'公司简介 品牌背景 创办 历史 总部 校区 成功案例 创始 机构 简称','业务':'国际教育 智慧教育 业务 语言培训 背景提升 研学','政策':'签证 移民 政策 申请条件 门槛 留学政策 录取要求','推荐':'推荐 项目对比 适合 学历方向 留学方案 比较','活动':'活动 报名 参加 预约讲座 分享会 开放日 见面会','常见问题':'申请流程 费用 收费 退费政策 缴费 退款条件','闲聊':'你好 谢谢 真棒 聊天 闲聊 有点紧张 嘿嘿 哈喽'}
STUDENT={'行政':'请假 请假审批 销假 行政申请','关怀':'情绪 紧张 失眠 苦恼 焦虑 压力 孤单 失落 心情','反馈':'投诉 建议 反馈 工单 申诉','考务':'考试 论文 截止 成绩 学分 提醒 DDL 考期','进度':'文书 签证 申请进度 审核 申请状态 申请结果','生活':'生活 交通 保险 医院 医疗 就医 看病 报警 紧急求助 证件遗失','升学':'硕士 升学 读研 学历提升 个性推荐 读博 硕博 深造'}
def features(s):
    s=s.lower()
    return Counter(word[n:n+2] for word in s.split() for n in range(len(word)-1))
def train(examples):
    corpus={k:features(v) for k,v in examples.items()}
    idf={f:1+math.log((1+len(corpus))/(1+sum(f in row for row in corpus.values()))) for f in set().union(*corpus.values())}
    return corpus,idf
MODELS={True:train(STUDENT),False:train(CUSTOMER)}
def classify(q,student=False):
    corpus,weights=MODELS[student]
    query=features(q)
    def score(label):
        sample=corpus[label]
        num=sum(v*sample[f]*weights.get(f,0)**2 for f,v in query.items())
        return num/math.sqrt(sum((weights[f]*x)**2 for f,x in sample.items()))
    selected=sorted((k for k in corpus if score(k)>0.32),key=score,reverse=True)
    return selected or ['其他']

def daily(text):
    sections={'进展':[],'产出':[],'风险':[],'计划':[]}
    for piece in re.split(r'[。；;，,\n]|(?=明天|明日|下周|风险|遇到)',re.sub('^(写日报|记录日报|提交日报|口述日报)','',text)):
        if not piece.strip():continue
        key='风险' if re.search('风险|阻塞|逾期|未完成|延迟|待协助|困难|遇到|延期',piece) else '计划' if re.search('计划|明天|明日|下周|下一步',piece) else '产出' if re.search('完成|交付|签约|提交|产出|成交',piece) else '进展'
        sections[key].append(piece.strip())
    return {k:'；'.join(v)[:420] for k,v in sections.items() if v}

def lead_fields(text):
    def find(pattern):
        m=re.search(pattern,text)
        return m[1].strip() if m else ''
    cleaned=re.sub(r'^(?:帮我)?(?:新增|创建|记录|添加)(?:一位|一个)?(?:意向客户|客户|线索)[：: ]*','',text.strip())
    return {'alias':find_alias(cleaned),'channel':find(r'(?:来源|渠道|来自)[是为：: ]*([^，。；,\s]{1,20})'),
        'interest':find(r'(?:想了解|意向|想去|咨询|对)[为是：: ]*([^，。；,\s]{1,35})'),
        'phone':find(r'(?<!\d)(1[3-9]\d{9})(?!\d)')}
def find_alias(text):
    m=re.match(r'(?:姓名|客户|称呼)?[：: ]*([\u4e00-\u9fffA-Za-z·]{2,16}?)(?=，|,|。|\s|想了解|来自|意向|电话|$)',text)
    return m[1] if m else ''

def mood_signal(text):
    if re.search('自杀|自残|轻生|不想活|伤害自己',text):return 1
    if re.search('焦虑|压力|失眠|难过|孤独|冲突|想家|孤单|崩溃',text):return 2
    if re.search('很开心|非常开心|很顺利',text):return 5
    if re.search('开心|顺利|适应了',text):return 4
    return 3

def complaint(text):
    parts=[p for p in re.split('[。；！\n]',text) if p.strip()]
    if not parts:return text[:90]
    def important(p):return sum(k in p for k in ['投诉','延误','没有','未','无法','错误','希望','要求','退款','签证','影响','问题','迟到','漏'])
    return '；'.join(p[:65] for p in sorted(parts,key=important,reverse=True)[:2])[:128]
