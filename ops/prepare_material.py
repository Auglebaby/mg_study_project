from pathlib import Path
import re,json,unicodedata,sys
from backend.intake import extract,load_workbook
from backend.knowledge import clean
def sanitize(text):
    raw=unicodedata.normalize('NFKC',str(text)).replace('\u200b','')
    deny=r'就业|内线|年薪|工作签|高薪|薪酬|直接录取|签订.*合同|免APS|免德福|免费|名额有限|认证|留服|低息|成本|保过|通过率|申请成功|元/|欧/|元人民币|收费|账号|支付|转账|银行|缴费|保录取|保就业|包就业|保签|保证|承诺|永居|移民|收入|贷款|薪资|100%|百分之百|费用|收费|学费|人民币|万元|欧元|新币|\d元|[$￥@]|电话|联系方式|手机|邮箱|地址|微信号|公众号|http|QQ|分机|联系人|负责人|密码|开户|汇款|校长|董事|老师[:：]|部长|经理[:：]|简历|网址|[0-9][0-9 -]{6,}|免试|免签|免审核|录取率|成功率|零风险|全额|内部|占位|身份证|签证率|\[[^\]]+\]'
    return '。'.join(s.strip() for s in re.split('[。\n；]',raw) if len(s.strip())>=6 and not re.search(deny,s,re.I))

def generate(folder):
    root=Path(folder)
    material=[]
    def add(title,body,group,source):
        if len(body)<5:return
        material.append(dict(title=title,detail=body,scope=group,source=source))
    for folder in ('公司信息','公司业务','留学政策'):
        for p in sorted((root/folder).glob('*.docx')):
            if '新人' in p.name:continue
            body=extract('docx',p.read_bytes())[0][1]
            if p.stem=='企业信息':
                add('机构背景与发展历程',sanitize(body)[:350],'公共',p.name)
                continue
            lines=sanitize(body)
            group='公共'
            for j in range(0,len(lines),320):
                text=lines[j:j+350]
                if j and '。' in text:text=text.split('。',1)[1]
                if j+350<len(lines):text=text.rsplit('。',1)[0]
                add(p.stem+' · '+str(j//320+1),text,group,p.name)
    guide=next((root/'公司信息').glob('*新人*.docx'))
    text=extract('docx',guide.read_bytes())[0][1]
    for topic,words in [('IT 支持','电脑故障|设备序列|设备型号|IT服务台'),('会议室预订','会议室|预定|会议预约'),('新员工报到','报到|工牌|考勤|培训|班次|办公用品')]:
        detail=sanitize('\n'.join(x for x in text.splitlines() if re.search(words,x)))
        add(topic,detail[:550],'员工',guide.name)
    faq={}
    for p in (root/'公司信息').glob('*.xlsx'):
        book=load_workbook(p,read_only=True,data_only=True)
        for q,a,*rest in list(book.active.values)[1:]:
            if q and a:faq[unicodedata.normalize('NFKC',q.strip())]=a
        book.close()
    for line in (root/'公司信息/问答对文本版.txt').read_text('utf-8-sig').splitlines():
        if '\t' in line:
            q,a=line.split('\t',1)
            faq.setdefault(unicodedata.normalize('NFKC',q.strip()),a)
    for question,answer in faq.items():
        if not sanitize(question) or re.search('收费|费用|账号|学费|账户|薪|移民|永居|就业率|地址|联系|负责人|贷款|保证|报名费|优势|学员案例',question):continue
        short=sanitize(answer)
        if short and len(short)>=.55*len(answer):add(question,short[:550],'公共','企业 FAQ')
    print('资料',len(material),'FAQ',sum(x['source']=='企业 FAQ' for x in material))
    output=Path(__file__).resolve().parents[1]/'local'/'private'/'material-draft.json'
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x',encoding='utf8') as out:json.dump(material,out,ensure_ascii=False,indent=1)
if __name__=='__main__':generate(sys.argv[1])
