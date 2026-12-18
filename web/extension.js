let crmPart='leads',crmPage=1,sampleMode=false
const extraLabels={offers:'院校项目',applications:'院校申请',security:'账号与授权',cohort:'渠道分析',evaluation:'模型评测',ops:'运行值班',logs:'操作日志'}
function extraPages(){
 return ['offers',...(care()||role('student','parent')?['applications']:[]),...(boss()?['cohort','evaluation','ops','logs']:[]),...(!guest()?['security']:[])]
}
const hidden65=(k,v)=>'<input type="hidden" name="'+E(k)+'" value="'+E(v)+'">'
const choose65=(k,label,items,none='')=>'<label>'+E(label)+'<select name="'+k+'"'+(none?' required':'')+'>'+(none?'<option value="">'+E(none)+'</option>':'')+items.map(([v,t])=>'<option value="'+E(v)+'">'+E(t)+'</option>').join('')+'</select></label>'
function pickOffer(){
 return D.offers?.length?choose65('offer','按院校版本评估（单人）',[['','按国家评估'],...D.offers.map(p=>[p.rid,p.title+' V'+p.version])]):''
}
const kv=(k,v)=>'<p><b>'+E(k)+'</b>　'+E(v)+'</p>'
const campusPhoto=p=>p.photo?'<img class="campus-photo" loading="lazy" src="'+E(p.photo)+'" alt="'+E(p.school)+' 校园照片">':''
function offerInfo(p){
 return campusPhoto(p)+'<details><summary>版本 '+E(p.version)+' · 有效至 '+E(p.until)+'</summary>'+kv('学历',p.backgrounds.join(' / '))+kv('材料',p.materials.join(' / '))+kv('费用',p.fees.map(f=>f.item+' '+f.amount+' '+p.currency).join(' · '))+kv('依据',p.source)+(p.reviewer?kv('复核人',p.reviewer):'')+'</details>'
}
let offerFilter='',offerPage=1
function offers65(){
 const matches=D.offers.filter(x=>!offerFilter||x.country===offerFilter)
 const visible=matches,pager=''
 const filters=destinationTabs('offer-filter',offerFilter)

 return catalogPromo('offer-filter')+(sales()?actions(btn('新增院校版本','offer_create','','primary')):'')+filters+section('开放申请 · '+matches.length,list(visible,p=>row(p,actions(sales()&&btn(p.photo?'更换图片':'上传图片','offer_create',p.rid),role('student')&&btn('开始申请','apply_start',p.rid,'primary'),pages().includes('assess')&&btn('按此评估','match_offer',p.rid)),offerInfo(p)),'暂无有效院校版本。可在课程与项目查看其他服务。')+pager,'分项费用仅供核对，缴费结果由工作人员人工核验。')+(sales()?section('版本记录',list(D.records.filter(p=>!offerFilter||p.country===offerFilter),p=>row(p,boss()&&['待复核','上架'].includes(p.state)?btn('复核与下架','offer_review',p.rid):'',tag('提交 · '+p.owner)+offerInfo(p)))):'')
}
function applications65(){
 const student=role('student')
 if(role('parent'))return section('已获授权的进度',list(D.items,p=>row(p,'',tag('授权至 '+p.until)),'暂无有效授权。请由学员在院校申请中授权。'),'仅展示学校项目与当前进度。')
 return (student?actions(go('offers','选择院校','primary')):'')+section(student?'我的申请':'学员申请',list(D.items,x=>{
  const step=D.stages.indexOf(x.state),edit=student&&step===0
  const files=x.offer.materials.map((name,i)=>{
   const history=x.files.filter(f=>f.index===i)
   return '<div class="doc65">'+kv(name,history.length?'已交 V'+history.length:'待补齐')+actions(...history.map(f=>btn('下载 V'+f.version,'apply_download',x.rid+':'+f.rid)),edit&&btn(history.length?'更新材料':'上传','apply_upload',x.rid+':'+i))+'</div>'
  }).join('')
  return row({title:x.title,state:x.state,detail:'学员 '+x.owner},'',offerInfo(x.offer)+files+
   actions(((student&&step===0)||(!student&&step>0&&step<D.stages.length-1))&&btn(step===0?'送交审核':'处理进度','apply_progress',x.rid,'primary'),student&&btn('授权家长','apply_share',x.rid))+
   x.shares.map(g=>actions(tag(g.parent+' · 至 '+g.until),btn('撤销授权','apply_revoke',x.rid+':'+g.rid))).join('')+
   x.history.slice().reverse().map(y=>kv(y.date+' · '+y.status,y.detail)).join(''))
 }))
}
function security65(){
 const a=section('动态验证码',D.enabled?tag('已开启 · 登录时验证'):btn('绑定验证器','mfa_begin'),'使用支持六位动态码的验证器。绑定完成后需重新登录。')
 const b=section('我的临时权限',list(D.grants,g=>row({title:g.scope+' · '+(g.progress?.title||g.value),detail:'至 '+g.until,state:g.progress?.next})))
 if(!boss())return a+b
 return '<div class="pair">'+a+b+'</div>'+section('审批协作',actions(btn('发起申请','access_request','','primary'))+list(D.pending,x=>row({...x,title:x.target+' · '+x.title},btn('审批','access_review',x.rid),tag([x.owner,x.value,x.until].filter(Boolean).join(' · '))),'暂无待审批申请'),'申请人和审批人须不同，且至少一人为管理员。')+
 section('有效授权',list(D.issued,g=>row({title:g.owner+' · '+g.scope,detail:g.value+' · 至 '+g.until},btn('撤销','access_revoke',g.rid))))+
 section('账号状态',table([['账号','角色','部门','状态'],...D.users.map(x=>[x.name,rolesCN[x.role]||x.role,x.team,x.state])]))+
 section('最近审计',list(D.audit,x=>row({title:x.actor+' · '+x.action,detail:x.time+' · '+x.target})))
}
function crmRow(x){
   if(crmPart==='pool')return row(x,btn('认领','claim',x.rid),tag('建议顾问 '+x.suggest))
   if(crmPart==='leads')return row(x,x.state==='跟进中'?actions(x.callable&&btn('查看授权号码','contact',x.rid),btn('跟进','follow',x.rid),btn('编辑','leadedit',x.rid),btn('变更状态','finish',x.rid)):'',kv(x.alias||x.owner,x.contact))
   return row({...x,title:x.title||x.lead},'',tag(x.owner+' · '+x.created.slice(0,10)))
 }
function crm65(){
 const name={leads:'跟进记录',pool:'待认领',follow:'跟进明细',customers:'正式客户'},count=D.totals[crmPart],n=Math.max(1,Math.ceil(count/10))
 const pager=mobile()?'':actions(crmPage>1&&btn('上一页','crm-page',crmPage-1),tag(crmPage+' / '+n),crmPage<n&&btn('下一页','crm-page',crmPage+1))
 return (B.demo?destinationTabs('lead-country',leadFilter):'')+actions(btn('新增咨询','prospect','','primary'),go('assess','批量研判'))+
 actions(...Object.entries(name).map(([k,t])=>btn(t,'crm-tab',k,k===crmPart?'primary':'minor')))+
 section(name[crmPart]+' · '+count,list(D[crmPart],crmRow)+pager)
}
function cohort65(){
 const money=n=>n==null?'未录入':'¥'+(n/100).toFixed(2)
 return actions(B.demo&&btn(sampleMode?'切换业务数据':'查看合成样本','sample_mode'),btn('登记月度花费','channel_spend'),btn('刷新汇总','refresh_cohort','','primary'))+
 section(sampleMode?'合成样本 · 仅供演练':'业务数据 · 已排除合成样本',kv('上次汇总',D.stamp)+list(D.items,x=>row({title:x.month+' · '+x.channel,state:x.total+' 条'},'',
 kv('跟进 / 签约 / 流失',[x.open,x.won,x.lost].join(' / '))+kv('有效率 / 转化率',[x.effective,x.conversion].map(v=>v==null?'—':v+'%').join(' / '))+kv('月度花费 / 获客成本',money(x.spent)+' / '+(x.cac_cents==null?'—':money(x.cac_cents)))+kv('签约周期中位数',x.median_days==null?'—':x.median_days+' 天')+kv('预计新增签约',x.expected_wins??'样本不足'))),'按建档月统计。有跟进记录或已签约计为有效。结案满 10 条后，以签约占结案比例估算在跟线索的签约数。')
}
function ops65(){
 return section('投递与值班',kv('最近心跳',D.heartbeat||'未收到')+kv('值班人',D.duty)+actions(btn('更换值班人','set_duty'),btn('刷新','refresh'))+actions(...Object.entries(D.targets).map(([k,v])=>tag(k+(v?' · 已配置':' · 待配置'))))+list(D.warnings,t=>kv('提醒',t),'当前无告警'))+
 section('待处理队列',actions(...Object.entries(D.counts).map(([k,n])=>tag(k+' '+n)))+list(D.items,x=>row({title:x.owner+' · '+x.kind,state:x.state,detail:'尝试 '+(x.attempts||0)+' 次'+(x.dueAt?' · '+new Date(x.dueAt*1000).toLocaleString():'')},['待补偿','待重试'].includes(x.state)?btn('重新入队','retry_event',x.rid):''),'没有未完成的投递'),'每类展示最近 50 条。接收方须按事件编号去重。')
}
function eval65(){
 const names={passed:'标注命中',cited:'预期依据召回',handoff:'转人工判断一致',unverified:'非逐字引用待复核'}
 return section('最近 100 次评测',actions(...Object.entries(D.summary).map(([k,v])=>tag(names[k]+' '+(v==null?'—':v+'%'))))+kv('最近 '+D.calls+' 次模型调用',D.tokens+' 个已知 token · '+D.unknown+' 次用量未知')+kv('合计 / 平均每次',D.cost==null?'缺少计量或单价':'¥'+D.cost+' / ¥'+(D.cost/D.calls).toFixed(6)),'对照风险分类和知识检索，非逐字引用需人工复核。演示网关不提供真实账单。')+
 section('标注用例',actions(btn('新增用例','case_add','','primary'))+list(D.cases,x=>row({...x,detail:x.question},btn('运行','case_run',x.rid),tag(x.role+' · '+x.expected))))+
 section('评测历史',list(D.history,x=>row({...x,state:x.passed?'命中':'需复核',detail:x.answer||x.detected||'无依据'},'',tag(x.role)+tag(x.sources.join(' / ')))))
}
function logs65(){
 const rows65=[['接收时间','来源','操作','结果','耗时 ms','标识'],...(D.activity||[]).map(x=>[new Date(x.at).toLocaleString('zh-CN'),x.source==='browser'?'浏览器':'服务端',x.name,x.status==='observed'?'已观察':x.status==='failed'?'失败':x.status,x.ms,String(x.actor||'').slice(0,10)])]
 return section('服务健康',Object.entries(D.health||{}).map(([k,v])=>tag(k+' · '+(v?'在线':'异常'))).join(''))+
 section('操作审计',list(D.audit,x=>row(x,'',tag(x.owner)+' '+E(String(x.created||'').slice(0,16)))),'暂无操作审计记录')+
 section('最近操作记录 · '+(D.activity||[]).length,table(rows65),'仅显示脱敏代号。点击记录与接口处理结果分别列出。')
}
function reminder65(){
 if(!role('student'))return ''
 const x=B.checkin
 const note=B.notices.find(n=>n.topic==='assistant-checkin'&&n.state==='未读')
 return '<aside class="care65">'+(note?kv('助手留言',note.title)+btn('知道了','notice',note.rid):'')+
 '<details><summary>学习关怀 · '+(x.enabled?'已开启':'已关闭')+'</summary><p>从最近一次发消息起满 7 天提醒一次。再次联系后重新计时。仅本人可见。</p>'+
 actions(btn(x.enabled?'关闭关怀':'开启关怀','checkin_toggle'),B.demo&&x.enabled&&x.contacted&&!x.sent&&btn('模拟七天未联系','checkin_preview'))+'</details></aside>'
}
const extraWork={offers:offers65,applications:applications65,security:security65,cohort:cohort65,ops:ops65,evaluation:eval65,logs:logs65,leads:crm65}
async function more65(a,id){
 const [rid,extra]=id.split(':')
 const app=D.items?.find?.(x=>x.rid===rid)
 const show=(label,body,key=rid)=>{pop(label,form(a,body,'确认提交',key));return true}
 switch(a){
 case 'checkin_toggle':await submit(a,{enabled:!B.checkin.enabled});return true
 case 'sample_mode':sampleMode=!sampleMode;await render(view);return true
 case 'refresh_cohort':await submit(a,{sample:sampleMode?'1':'0'});return true
 case 'crm-page':crmPage=Number(id);await render(view);return true
 case 'crm-tab':crmPart=id;crmPage=1;await render(view);return true
 case 'match_offer':await render('assess');if($('[name=offer]'))$('[name=offer]').value=id;return true
 case 'offer_create':{
  const source=D.offers.find(p=>p.rid===id)
  show(source?'更新院校图片 · 提交新版本':'院校与入学季',input('country','国家',D.countries)+input('school','院校')+'<label>院校图片（选填，JPG、PNG 或 WebP，最大 3 MB）<input type="file" name="picture" accept="image/jpeg,image/png,image/webp"><img class="poster-preview" hidden alt="院校照片预览"></label>'+input('major','专业')+input('term','入学季')+input('backgrounds','学历要求，多项用逗号分隔')+input('materials','申请材料，多项用逗号分隔')+input('currency','三位币种代码','text','CNY')+input('fees','分项费用，每行一项，例如 学费：1200.00','area')+input('source','本版材料、费用与条件的共同来源')+input('until','有效至','date',B.day),'')
  if(!source){
   const form=modal.querySelector('form')
   form.insertAdjacentHTML('afterbegin','<p class="muted">提交后进入版本记录，需另一位主管或管理员复核后上架。</p>')
   form.querySelector('.primary').textContent='提交复核'
  }
  if(source){
   const fields=modal.querySelector('form').elements
   for(const key of ['country','school','major','term','backgrounds','materials','currency','source','until','fees']){
    const value=source[key]
    fields[key].value=key==='fees'?value.map(f=>f.item+'：'+f.amount).join('\n'):Array.isArray(value)?value.join('，'):value
    fields[key].disabled=true
   }
   fields.picture.required=true
   const form=modal.querySelector('form')
   form.insertAdjacentHTML('afterbegin',hidden65('original',source.rid)+'<p>仅修改图片，原版继续展示。新图经另一人复核后发布。</p>')
  }
  return true
 }
 case 'offer_review':{
  const p=D.records.find(x=>x.rid===id)
  return show('审核院校版本',offerInfo(p)+input('status','处理结果',p.state==='上架'?['下架']:['驳回','上架']))
 }
 case 'apply_start':return show('开始申请',offerInfo(D.offers.find(x=>x.rid===id))+check('confirm','确认项目和申请版本'))
 case 'apply_upload':return show('提交 '+app.offer.materials[extra],hidden65('revision',app.revision)+hidden65('index',extra)+'<label>申请材料，最大 6 MB<input name="file" type="file" required accept=".txt,.pdf,.png,.jpg,.jpeg"></label>')
 case 'apply_download':await submit(a,{id:rid,fileId:extra});return true
 case 'apply_share':return show('授权查看进度',input('parent','家长账号')+input('until','到期日，最长 90 天','date',B.day)+check('consent','同意此账号查看该院校申请的进度，不包含申请材料'))
 case 'apply_revoke':return show('撤销家长查看权限',hidden65('grant',extra)+check('confirm','立即撤销'))
 case 'apply_progress':{
  const step=D.stages.indexOf(app.state)
  return show('更新进度',hidden65('revision',app.revision)+input('status','下一步',step===1?[D.stages[2],D.stages[0]]:[D.stages[step+1]])+detail('说明或回执'))
 }
 case 'mfa_begin':return show('验证当前身份',input('password','当前密码','password'))
 case 'access_request':return show('申请账号变更',choose65('target','操作对象',D.users.filter(x=>x.role!=='admin'&&x.name!==B.user).map(x=>[x.name,x.name+' · '+x.team+' · '+x.state]),'选择账号')+input('kind','变更',['部门','项目','调岗','停用','启用','重置动态码'])+input('scopeValue','部门名称或项目编号（调岗填新部门）','text','',true)+input('until','临时授权有效至，最长 30 天','date',B.day,true)+detail('事由'))
 case 'access_review':return show('审批申请',input('status','结论',['驳回','批准']))
 case 'retry_event':case 'access_revoke':return show('确认操作',check('confirm',a==='retry_event'?'重新投递该事件':'撤销此权限'))
 case 'set_duty':return show('更换值班人',input('name','在岗主管或管理员账号','text',D.duty))
 case 'channel_spend':return show('登记当月渠道总费用',hidden65('sample',sampleMode?'1':'0')+input('month','建档月份','month',B.day.slice(0,7))+input('channel','渠道全名')+input('amount','人民币元，同月同渠道覆盖原金额','number'))
 case 'case_add':return show('添加标注用例',input('country','国家',D.countries)+input('role','提问身份',['guest','student','staff'])+input('risk','人工风险标注',['常规','退费退单','家庭困难','紧急关怀'])+input('question','测试问题，请勿使用真实个人信息','area')+input('expected','常规问题的预期引用片段','text','',true))
 }
 return false
}
function result65(op,res){
 if(op==='mfa_begin'){
  pop('绑定验证器',kv('请手动录入下方密钥，五分钟内有效',res.secret)+form('mfa_confirm',input('otp','验证器中的六位动态码'),'确认绑定'))
  return true
 }
 if(res.relogin){location.replace(location.pathname);return true}
 if(op==='apply_download'){
  const link=document.createElement('a')
  link.href=URL.createObjectURL(new Blob([Uint8Array.from(atob(res.base64),c=>c.charCodeAt(0))],{type:'application/octet-stream'}))
  link.download=res.name;link.click();setTimeout(()=>URL.revokeObjectURL(link.href),30000);return true
 }
 return false
}
