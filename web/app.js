const wxMode=/MicroMessenger/i.test(navigator.userAgent)||location.hash==='#wechat'
const requestID=()=>Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,'0')).join('')
const logo=`<svg class="crest" viewBox="0 0 58 50" width="47" height="43" fill="none" aria-hidden="true"><g fill="currentColor"><path d="M2 20Q16 21 27 37L27 45Q18 34 2 32ZM56 20Q42 21 31 37V45Q40 34 56 32Z"/><path d="M9 10Q26 15 27 33Q19 20 9 19ZM49 10Q32 15 31 33Q39 20 49 19Z"/></g><circle cx="29" cy="9.8" r="6.3" fill="var(--metal,#bc8c43)"/><path d="M3 36Q16 36 26 46M55 36Q42 36 32 46" stroke="var(--metal,#bc8c43)" stroke-width="2.1" stroke-linecap="round"/></svg>`

const $=x=>document.querySelector(x),main=$('main'),modal=$('dialog')
const E=s=>String(s??'').replace(/[&<>"']/g,a=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[a]))
let eventPage=1,countryFilter='',leadFilter='',B={},D={},view='',report=null,latest=[],busy=false,rec,timer,promptPhone=false,chat=[],draft='',seq=0,adminTab='overview'
const labels={...extraLabels,home:'首页',catalog:'课程与项目',assess:'客户研判',events:'活动报名',chat:'咨询助手',orders:'业务办理',inbox:'消息待办',daily:'我的日报',leads:'客户跟进',study:'学业进度',help:'请假与反馈',reports:'经营报告',admin:'系统管理',team:'组织通讯录'}
const role=(...rs)=>rs.includes(B.role),boss=()=>role('manager','admin'),sales=()=>boss()||role('staff'),care=()=>boss()||role('care'),emp=()=>sales()||care()||role('finance'),guest=()=>role('guest')
const btn=(txt,act,id='',cls='minor',extra='')=>`<button type="button" data-act="${act}" data-id="${E(id)}" class="${cls}" ${extra}>${E(txt)}</button>`
const go=(p,t=labels[p],cls='minor')=>btn(t,'go',p,cls)
const section=(t,b,sub='')=>`<section><h2>${E(t)}</h2>${sub?`<p class="muted">${E(sub)}</p>`:''}${b}</section>`
const list=(items,render,none='暂时没有记录')=>(items||[]).map(render).join('')||`<p class="empty">${E(none)}</p>`
const tag=t=>t?`<small>${E(t)}</small>`:''
const actions=(...items)=>`<div class="actions">${items.filter(Boolean).join('')}</div>`
const row=(x,buttons='',lines='')=>`<article><div><h3>${E(x.title||x.kind||x.action||x.owner)} ${tag(x.state)}</h3><p>${E([x.due,x.time,x.location,x.mode,x.detail,x.reply,x.last,x.level,x.reason].filter(Boolean).join(' · '))}</p>${lines}</div>${actions(buttons)}</article>`
const input=(name,title,kind='text',value='',opt=false)=>`<label>${E(title)}${kind==='area'?`<textarea name="${name}" rows="3" ${opt?'':'required'}>${E(value)}</textarea>`:Array.isArray(kind)?`<select name="${name}">${kind.map(x=>`<option>${E(x)}</option>`).join('')}</select>`:`<input type="${kind}" ${kind==='number'?'step="any"':''} name="${name}" value="${E(value)}" ${opt?'':'required'}>`}</label>`
const check=(k,t)=>`<label class="check"><input name="${k}" type="checkbox" required>${E(t)}</label>`
const form=(op,body,title='确认提交',id='',attr='')=>`<form data-op="${op}" data-id="${E(id)}" ${attr}>${body}<div class="actions"><button class="primary">${E(title)}</button></div></form>`
const fieldTitle=(title='名称')=>input('title',title)
const detail=(label='说明',val='')=>input('detail',label,'area',val)
const date=(t='日期')=>input('due',t,'date',B.day)
const voice=()=>B.asr?btn('语音输入','mic'):''
const mobile=()=>matchMedia('(max-width:760px)').matches
let flash
function toast(t){$('#toast').textContent=t;$('#toast').classList.add('show');clearTimeout(flash);flash=setTimeout(()=>$('#toast').classList.remove('show'),3600)}
modal.addEventListener('close',()=>{if(!modal.open&&modal.querySelector('.self-panel'))modal.replaceChildren()})
function pop(title,html){modal.innerHTML=btn('关闭','close','','close')+'<h2>'+E(title)+'</h2>'+html;updatePoster(modal.querySelector('select[name=image]'));if(!modal.open)modal.showModal()}
// Keep the actual form (including the selected File) only in this tab.
let pausedOffer=null
function pauseOffer(){
 if(pausedOffer||!modal.open||!modal.querySelector('form[data-op=offer_create]'))return
 const content=document.createDocumentFragment()
 const top=modal.scrollTop
 while(modal.firstChild)content.append(modal.firstChild)
 pausedOffer={content,top,account:B.user,role:B.role}
 entry('login',B.user)
 modal.querySelector('h2').textContent='重新登录，继续录入'
 modal.querySelector('.entry>p').textContent='登录已过期。院校资料和图片暂存在当前页面，请用原账号登录。刷新或离开页面会丢失本次填写。'
 modal.querySelector('.entrySwitch').remove()
 modal.querySelector('.close').textContent='放弃'
 modal.querySelector('[name=name]').readOnly=true
 modal.querySelector('.primary').textContent='登录并恢复表单'
 modal.querySelector('[name=password]').focus()
 modal.scrollTop=0
}
function abandonOffer(){
 if(!busy&&confirm('放弃本次院校录入并返回首页？未提交的内容将丢失。')){
  pausedOffer=null
  location.replace(location.pathname)
 }
}
modal.addEventListener('cancel',e=>{
 if(pausedOffer){e.preventDefault();abandonOffer()}
})
async function resumeOffer(){
 const base=await api('base')
 if(base.user!==pausedOffer.account||base.role!==pausedOffer.role){
  pausedOffer=null
  location.replace(location.pathname)
  return
 }
 B=base
 header()
 const {content,top}=pausedOffer
 pausedOffer=null
 modal.replaceChildren(content)
 modal.querySelector('.error')?.remove()
 const form=modal.querySelector('form')
 form.insertAdjacentHTML('beforeend','<p class="self-note" role="status">院校资料已恢复，请核对后再次提交。</p>')
 modal.scrollTop=top
 form.querySelector('.primary').focus({preventScroll:true})
}
async function api(path,body){
 if(['login','logout'].includes(path))activity.flush()
 const res=await fetch('/api/'+path,body?{method:'POST',headers:{'Content-Type':'application/json','X-MX':'1','X-Request-Id':requestID()},body:JSON.stringify(body)}:{}).catch(err=>{activity.queue('failure','network');throw err})
 const x=await res.json()
 if(res.ok&&path==='base')activity.bind(x.auditTag)
 if(res.headers.get('X-Audit-Status'))$('#audit-state').hidden=false
 if(!res.ok){
  const expired=res.status===401&&B.user&&/会话已过期|账号或权限已变化/.test(x.detail)
  if(expired&&!pausedOffer&&!(modal.open&&modal.querySelector('form[data-op=offer_create]'))){
   location.replace(location.pathname)
   throw Error('请重新登录')
  }
  const err=Error(typeof x.detail==='string'?x.detail:'请检查输入或服务状态')
  err.status=res.status
  throw err
 }
 return x
}
function pages(){
 if(role('care'))return ['inbox','study','applications','help','chat']
 return (emp()?['inbox','chat','assess','leads','daily','team','study','help','orders','events','reports','admin','catalog']:['home','catalog','assess','events','chat','orders','study','help','inbox']).filter(k=>({leads:sales(),assess:!emp()||sales(),reports:boss(),admin:role('admin'),study:care()||role('student'),orders:!guest(),help:!guest()})[k]!==false).concat(extraPages())
}
function subscriptionsPanel(kinds){
 const active=D.subscriptions||[]
 const available=kinds.filter(k=>!active.some(x=>x.kind===k))
 const control=available.length?form('subscribe',input('kind','订阅模板',available),'添加订阅'):''
 const mine=list(active,x=>row(x,actions(btn('生成本期','schedule_run',x.rid),btn('暂停','unsubscribe',x.rid)),tag(x.period?'最近一期截至 '+x.period:'等待首次生成')),'尚未订阅报告')
 return section('定期报告',control+mine,'服务运行时每小时检查。日报取昨天，其他模板取上个完整自然周。同一周期只生成一次。')+
 '<details class="archive"><summary>查看最近 20 份报告</summary>'+list(D.history,x=>row(x,btn('打开','report_open',x.rid),tag(String(x.created).slice(0,16).replace('T',' '))))+'</details>'
}
function knowledgeDialogs(op){
 const scope=input('scope','资料可见范围',['公共','员工','学员'])
 if(op==='knowledge_import'){
  const until=new Date(new Date(B.day+'T00:00:00Z').getTime()+30*86400000).toISOString().slice(0,10)
  pop('导入知识草稿',form(op,fieldTitle('资料名称')+scope+input('until','复核期限','date',until)+
   '<label>上传文件 · 最大 6 MB<input name="file" type="file" required accept=".pdf,.docx,.xlsx,.csv,.tsv,.txt,.md"></label><p class="muted">分段去重后进入待审核区，每次最多 200 段。审核发布后才会用于问答。</p>','导入待审区'))
  return true
 }
 if(op==='knowledge_search'){
  pop('检索预览',form(op,input('scope','模拟读取身份',['公共','员工','学员'])+input('text','模拟问题'),'查询命中资料'))
  return true
 }
 return false
}
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&$('nav.open')){$('nav').classList.remove('open');$('.menu').setAttribute('aria-expanded','false');$('.menu').focus()}
})
function header(){
 let active=pages(),count=B.notices.filter(x=>x.state==='未读').length
 const openTasks=(B.tasks||[]).filter(x=>x.state==='待办').length
 const msgCount=count+openTasks
 const bellHtml=B.user&&!role('admin')?`<button type="button" class="bell" data-act="go" data-id="inbox" aria-label="消息待办，${msgCount} 条未办"><svg aria-hidden="true" width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M5 10a7 7 0 0 1 14 0v4l2 4H3l2-4zm4 10q3 4 6 0"/></svg>${msgCount?`<span class="badge">${msgCount>99?'99+':msgCount}</span>`:''}</button>`:''
 const groups=[['我的工作','inbox daily team chat'],['招生与服务','leads assess catalog offers applications orders events study help'],['经营与管理','reports cohort evaluation ops admin logs security']]
 const link=k=>go(k,(k==='assess'&&!emp()?'升学评估':k==='chat'&&emp()?'员工助手':labels[k])+(k==='admin'&&B.waiting?' '+B.waiting:''),view===k?'current':'plain').replace('</button>',k==='inbox'&&msgCount?'<span class="inbox-badge">'+(msgCount>99?'99+':msgCount)+'</span></button>':'</button>').replace('<button ',view===k?'<button aria-current="page" ':'<button ')
 let nav=emp()?groups.map(([title,keys])=>{
  const items=keys.split(' ').filter(k=>active.includes(k)).map(link).join('')
  return items?'<span class="nav-group">'+title+'</span>'+items:''
 }).join(''):active.map(link).join('')
 const oldNav=$('nav'),offset=oldNav?.scrollTop||0
 $('header').innerHTML=`<div class="bar"><button class="brand" data-act="go" data-id="${active[0]}">${logo}<strong>镁学服务</strong></button><nav aria-label="主导航" id="site-nav">${nav}</nav><div class="access">${guest()?btn('注册','register','','plain')+btn('登录','login','','primary'):bellHtml+accountAccess()}${btn('菜单','menu','','menu','aria-expanded="false" aria-controls="site-nav"')}</div></div>`
 document.body.classList.toggle('desk',emp())
 $('nav').scrollTop=offset
 if(B.demo)$('footer span:last-child').textContent='本机服务 · 仅使用虚构资料 · 数据保存在本机';if(B.trial)$('footer span:last-child').textContent='临时测试库 · 仅限虚构资料 · 停止数据库后数据不保留'
}
const destinationTabs=(act,value)=>'<div class="countries" role="group" aria-label="按目的地筛选">'+['',...B.countries].map(k=>btn(k||'全部',act,k,k===value?'primary':'minor','aria-pressed="'+(k===value)+'"')).join('')+'</div>'
const program=(p,i)=>`<div class="program"><div class="photo pic${i%5}" data-tone="${i%5}">${promoImage(p)?'<img src="/assets/'+promoImage(p)+'" alt="'+E(p.country||p.title)+'宣传图" loading="lazy">':''}</div><div class="info"><span class="over">${String(i+1).padStart(2,'0')}　/　${E(p.group)}${p.synthetic?' · 模拟项目':''}</span><h3>${E(p.title)}</h3><p>${E(p.detail)}</p><p>${E(p.special)}</p>${actions(btn('咨询项目 ↗','ask',p.title,'text'),p.group==='国际教育'&&pages().includes('assess')&&btn('评估','choose-country',p.country||p.title.slice(0,p.title==='新加坡升学'?3:2)),!guest()&&btn('申请办理','order-project',p.rid))}</div></div>`
function catalog(){
 const order=['德国双元制','新加坡升学','未来学习空间','探索与实践','校区成长班']
 const rank=p=>p.country?B.countries.indexOf(p.country)+.01:order.indexOf(p.title)+(order.indexOf(p.title)>=2?8:0)
 const items=B.projects.filter(p=>!countryFilter||p.title.startsWith(countryFilter)).sort((a,b)=>rank(a)-rank(b))
 return catalogPromo()+destinationTabs('country',countryFilter)+'<div class="programs">'+list(items,program,'暂无该目的地项目')+'</div>'
}
const pathways=()=>'<div class="paths">'+[
 ['offers','院校项目','对照申请条件与所需材料','M3 10 16 3l13 7-13 7Z M8 13v8q8 7 16 0v-8M29 10v12'],
 ['events','近期活动','预约讲座，体验校园生活','M4 7h24v21H4zM4 13h24M10 4v6m12-6v6M11 21l3 3 7-7'],
 ['chat','咨询助手','先和助手聊聊你的计划','M4 6h24v17H15l-8 6v-6H4zM10 13h12m-12 5h7']
].map(([id,title,detail,path])=>`<button data-act="go" data-id="${id}"><svg viewBox="0 0 32 32" aria-hidden="true" fill="none" stroke-width="1.55" stroke-linejoin="round" stroke-linecap="round"><path d="${path}"/></svg><strong>${title}<span>${detail}</span></strong><b aria-hidden="true">→</b></button>`).join('')+'</div>'
const hero=()=>campusCover()+`${pathways()}<div class="intro"><div><span class="over">EXPLORE　 /　 探索</span><h2>从兴趣出发</h2></div>${go('catalog','全部课程与项目　↗')}</div>${catalog()}`
function comparison(x){
 return `<div class="comparison"><h3>${E(x.source)} ${tag(x.state||'初评')}</h3><div class="pair">${x.plans.map(p=>`<div class="plan"><h3>${E(p.title)} <b>${E(p.score)}%</b></h3>${tag(p.status)}<p>${E(p.special)}</p>${Object.entries(p.dimensions).map(([k,v])=>`<div class="metric"><span>${E(k)}</span><meter min="0" max="100" value="${v||0}"></meter>${v==null?'待核实':v+'%'}</div>`).join('')}<p>可选路径　${E(p.plus)}</p><p>需留意　${E(p.minus)}</p>${p.checks?.length?'<details><summary>待核对事项</summary><ul>'+p.checks.map(k=>'<li>'+E(k)+'</li>').join('')+'</ul></details>':''}</div>`).join('')}</div>${actions(btn('打印研判报告','print'),x.rid&&btn('查看匹配分析','analysis',x.rid),x.state==='待复核'&&btn('更正重算','recheck',x.rid),x.state==='待复核'&&btn('确认后转入咨询池','prospect',x.rid,'primary'))}</div>`
}
let assessmentPage=1,selectedBatch=''
function reportPages(){
 if(guest())return ''
 if(mobile())return selectedBatch?btn('查看全部批次','batch-reset'):''
 return actions(selectedBatch&&btn('查看全部批次','batch-reset'),assessmentPage>1&&btn('上一页','batch-page',assessmentPage-1),tag('第 '+assessmentPage+' 页'),D.more&&btn('下一页','batch-page',assessmentPage+1))
}
function assessment(){
 return `<div class="split"><div>${section(emp()?'导入客户资料':'我的升学评估',form('intake',pickOffer()+input('destination','意向国家（批量导入请按材料识别）',['按材料识别',...B.countries])+`<label class="upload">上传简历或表格<input type="file" name="file" accept=".pdf,.docx,.xlsx,.csv,.tsv,.txt,.md,.jpg,.jpeg,.png"><span>PDF、Word、Excel、CSV、图片或文本，最大 6 MB</span></label>`+input('text','或粘贴文字，例如「19 岁，高中毕业，德语 A2，喜欢机械装配」','area','',true)+(emp()?input('channel','来源渠道','text','线下咨询'):'')+check('consent','已获得材料使用授权，同意本次解析'),'生成匹配报告'),B.trial?'临时测试环境，请仅使用虚构资料。':guest()?'游客资料仅在本次请求内解析，不保存原件。':'原件加密保存。表格首行为字段名，每位客户独占一行。扫描件和图片需配置私有 OCR。')}${section('联系许可',list(D.permissions,x=>row(x,x.state!=='已撤回'?btn('撤回许可','withdraw',x.rid):'')))}</div><div>${section(selectedBatch?'本批研判报告':'研判报告',reportPages()+list(guest()?latest:D.items,comparison,'请先提交资料。填写意向国家可匹配对应项目，未指定时对比德国和新加坡。')+(D.items?.length>3?reportPages():''),'分值表示已满足的维度权重，不代表录取概率。硬性条件优先。')}</div></div>`
}
function activityList(x){
 return (x.activities||[]).map(a=>'<article class="event-card"><img class="event-poster" src="/assets/event-'+E(a.image||'open')+'.svg" alt="'+E(a.title)+'宣传图" loading="lazy"><div><strong>'+E(a.title)+'</strong><p>'+E(a.detail)+'</p></div>'+(!emp()&&a.available?btn(guest()?'登录后报名':'确认报名',guest()?'login':'book',a.id,'primary'):tag(a.available?'开放':'已报名或名额已满'))+'</article>').join('')
}
function assistant(){
 let mem=guest()?localMem():''
 const msgs=list(chat,x=>{
  const mine=x.mine
  const pageBtn=x.page&&!mine&&(pages().includes(x.page)||x.page.startsWith('draft-'))?(x.page.startsWith('draft-')?btn('核对草稿','open-draft',chat.indexOf(x)):btn('查看相关页面','go',x.page)):''
  const extra=!mine&&((pageBtn||x.proposal||x.offer||B.tts))?'<div class="chat-actions">'+pageBtn+(x.proposal?btn('核对并处理','proposal',chat.indexOf(x)):'')+(x.offer?btn('同意本次使用','personal',chat.indexOf(x)):'')+(B.tts?btn('朗读','speak',x.text):'')+'</div>':''
  return '<div class="bubble '+(mine?'me':'ai')+'">'+(mine?E(x.text):md(x.text))+activityList(x)+(x.refs?.length&&!x.text.includes('**来源**')?'<div class="bubble-sources">来源：'+x.refs.map(E).join(' · ')+'</div>':'')+extra+'</div>'
 },'你好，我是镁学服务智能助手。升学规划、政策资讯、活动报名或学习支持，都可以直接问我。')
 return reminder65()+`<div class="chat-window"><div class="chat-panel-head"><span class="avatar">M</span><div><h2>镁学智能助手</h2><small>${emp()?'员工助手 · 办理与经营支持':role('student')?'学习与升学支持 · 隐私保护':'升学评估与咨询'}</small></div></div><div id="log" role="log" aria-label="会话记录">${msgs}</div><div class="chat-tools">${btn("定位","locate")}${btn("粘贴","paste-text")}${btn("到最新 ↓","jump-latest")}</div><form data-op="chat"><div class="chat-input"><textarea name="text" rows="2" required placeholder="直接描述你的问题，例如：想了解新加坡升学，或帮我查天气、设置一个提醒…">${E(draft)}</textarea>${voice()}<button class="primary">发送</button></div></form></div><div class="pair"><div>${section('常见问题',(role('care')?['今天有哪些待办','近期考试','请假审批','学生反馈']:emp()?['今天有哪些待办','本周线索','查通讯录','新员工入职','写日报 今天跟进了客户']:role('student')?['考试成绩','申请进度','学历提升建议','怎么请假','境外生活','有哪些活动']:['德国双元制的要求','新加坡升学','有哪些项目推荐','活动报名','缴费怎么确认']).map(t=>btn(t,'quick',t)).join(''))}${mem?section('继续了解',btn(mem+'的要求','quick',mem+'的要求')):''}${actions(btn('未解决','quick','未解决'),btn('转人工','quick','转人工'),btn('清除记忆','forget'))}</div><div>${guest()?section('需要老师联系你？','<p>自愿留下手机号，确认后生成顾问待办。你可在评估页撤回许可。</p>'+btn('预约回访','prospect')):section('快捷方式',actions(go('inbox','查看消息待办'),pages().includes('assess')&&go('assess','继续升学评估')))}</div></div>`
}
function localMem(){
 try{let item=JSON.parse(localStorage.getItem('mx-interest')||'{}');return Date.now()<item.until?item.title:''}catch{return ''}
}
function table(a){return '<div class="table"><table>'+a.map((row,i)=>'<tr>'+row.map(x=>i?'<td>'+E(x)+'</td>':'<th>'+E(x)+'</th>').join('')+'</tr>').join('')+'</table></div>'}
function listWrap(items,fn){return list(items,x=>row(x,fn?fn(x):''))}
function inbox(){
 const pending=[...B.alerts.filter(x=>x.state!=='已完成'),...B.cases.filter(x=>x.state!=='已完成'&&['要求人工','连续未解决'].includes(x.title))]
 const noticeList=list(B.notices,x=>'<article class="notify-item'+(x.state==='未读'?'':' read')+'" tabindex="0" role="button" data-act="notice-open" data-id="'+E(x.rid)+'"><div><h3>'+E(x.title)+' '+tag(x.state)+'</h3><p>'+E([x.topic&&!x.topic.startsWith('custom:')?x.topic:'',x.detail].filter(Boolean).join(' · '))+'</p></div><span class="notify-go">前往处理 →</span></article>','暂无消息')
 const taskList=list(B.tasks,x=>'<article class="notify-item" tabindex="0" data-act="task-open" data-id="'+E(x.rid)+'"><div><h3>'+E(x.title||'待办')+' '+tag(x.state)+'</h3><p>'+E([x.due,x.detail].filter(Boolean).join(' · '))+'</p></div>'+btn('完成','taskdone',x.rid,'minor')+'</article>','暂无待办')
 return inboxBanner()+ (B.pending?actions(...Object.entries(B.pending).map(([label,n])=>go('help',(label==='待审批'?'请假需要审批吗？':'反馈需要跟进吗？')+n+' 项'))):'')+(pending.length?section('待介入',listWrap(pending,x=>btn(x.state==='处理中'?'回复并结案':'接手并回复','intervene',x.rid,'primary'))):'')+`<div class="pair">${section('消息',noticeList)}${section('待办',taskList+(emp()?form('task',detail('新提醒')+date(),'添加待办'):''))}</div>`
}

function greeting65(){
 const h=new Date().getHours()
 return (h<11?'早上好':h<14?'中午好':h<18?'下午好':'晚上好')+'，'+B.label
}
function adminBody(){
 const tab=adminTab||'overview'
 const tabs=[['overview','工作总览'],['review','注册审核'],['knowledge','知识资料'],...(D.relay?[['relay','手机发信']]:[]),['delivery','外部投递'],['system','服务配置']]
 const heads={relay:'iPhone 手动发信',overview:'工作总览',review:'注册审核与账号',knowledge:'知识与资料',delivery:'外部投递',system:'服务与配置'}
 const side='<aside class="admin-side">'+tabs.map(([k,t])=>'<button type="button" data-act="admin-tab" data-id="'+k+'" class="'+(tab===k?'on':'')+'">'+t+(k==='review'&&B.waiting?'<span class="cnt">'+B.waiting+'</span>':'')+'</button>').join('')+'<button type="button" data-act="go" data-id="logs">操作日志</button></aside>'
 let body=''
 if(tab==='overview'){
  const unread=B.notices.filter(x=>x.state==='未读')
  const openTasks=(B.tasks||[]).filter(x=>x.state==='待办')
  const quick=[...(D.relay?[['手机发信','relay',D.relay.jobs.length+' 条待发送']]:[]),['注册审核','review',B.waiting+' 个待审核'],['消息待办','inbox',unread.length+' 条未读'],['经营报告','reports','查看经营数据'],['学员关怀','help','关注需跟进的学员'],['账号与授权','security','权限与动态码'],['操作日志','logs','查看关键操作记录']]
  body='<div class="admin-card"><h2>'+E(greeting65())+'</h2><p class="muted">今天 '+E(B.day)+'，以下是需要优先处理的事项。</p><div class="admin-quick">'+quick.map(([t,to,d])=>'<button type="button" data-act="go" data-id="'+to+'"><strong>'+E(t)+'</strong><small>'+E(d)+'</small></button>').join('')+'</div></div>'+
   '<div class="admin-grid"><div class="admin-card"><h2>待办消息 <span class="sub">'+unread.length+' 条未读</span></h2>'+list(unread.slice(0,6),x=>'<article class="notify-item" tabindex="0" role="button" data-act="notice-open" data-id="'+E(x.rid)+'"><div><h3>'+E(x.title)+'</h3><p>'+E([x.topic&&!x.topic.startsWith('custom:')?x.topic:'',x.detail].filter(Boolean).join(' · '))+'</p></div><span class="notify-go">前往 →</span></article>','暂无未读消息')+'</div>'+
   '<div class="admin-card"><h2>待办事项 <span class="sub">'+openTasks.length+' 项</span></h2>'+list(openTasks.slice(0,6),x=>'<article class="notify-item" tabindex="0" data-act="task-open" data-id="'+E(x.rid)+'"><div><h3>'+E(x.title||'待办')+'</h3><p>'+E([x.due,x.detail].filter(Boolean).join(' · '))+'</p></div><span class="notify-go">查看 →</span></article>','暂无待办')+'</div></div>'
 }else if(tab==='relay'&&D.relay){body=relayPanel(D.relay)
 }else if(tab==='review'){
  body=registrationDesk()+section('账号管理',actions(btn('开通账号','account','','primary'),btn('账号与授权','go','security')))
 }else if(tab==='knowledge'){
  body=section('知识资料',actions(btn('同步政策待审','policy_refresh'),!B.httpsMode&&btn('载入资料待审','material_pack'),btn('新增留学项目','destination_draft'),btn('新增知识','kb'),btn('导入资料','knowledge_import'),btn('检索预览','knowledge_search'))+list(D.docs,x=>row(x,btn(x.state==='已发布'?'下架':'审核发布','publish',x.rid),tag(x.scope)+tag(x.source)+tag(x.until)+tag(x.majors?.join(' · '))+tag(x.backgrounds?.join(' · ')))))
 }else if(tab==='delivery'){
  body=section('外部投递',list(D.events,x=>row(x,x.state!=='已投递'?btn('投递','send',x.rid):'',tag(x.owner))))
 }else if(tab==='system'){
  body=section('基础服务',Object.entries(D.health).map(([k,v])=>tag(k+' · '+(v?'在线':'异常'))).join(''))+
   section('接口配置',Object.entries(D.checks).map(([k,v])=>tag(k+' · '+(v?(B.demo?'本机联调':'已配置，待验证'):'未配置'))).join('')+table([['业务','调用顺序'],...Object.entries(D.models).map(([k,v])=>[k,v.map(i=>D.names[i]).join(' → ')])]))
 }
 return '<div class="admin-shell">'+side+'<div class="admin-main"><div class="admin-card"><h2>'+E(heads[tab]||'工作总览')+'</h2></div>'+body+'</div></div>'
}
function work(){
 let html=''
 const edit=(x,k)=>btn('编辑','edit',k+':'+x.rid)+btn('归档','remove',k+':'+x.rid)
 if(extraWork[view])return extraWork[view]()
 if(view==='daily'){
  html=section('填写日报',form('daily',detail('工作内容与明日计划',draft)+voice()+btn('整理为日报','parse-note','daily'),'保存草稿'))+section('日报记录',list(D.daily,x=>row(x,x.state==='草稿'?edit(x,'daily')+btn('提交','submit',x.rid,'primary'):'',tag(x.owner+' · '+x.created.slice(0,10)))))
 }else if(view==='team'){
  html=section('事业部',D.org.map(x=>row(x)).join(''))+section('组织通讯录','<div class="org-tree"><strong>镁学服务</strong>'+[...new Set(D.team.map(x=>x.team))].map(name=>'<details open><summary>'+E(name)+'</summary>'+list(D.team.filter(x=>x.team===name),x=>row(x,x.owner!==B.user?btn('站内联系','message',x.owner):'',E([x.owner,x.special,x.contact].join(' · '))))+'</details>').join('')+'</div>')
 }else if(view==='study'){
  html=(care()?actions(...['grade','progress','deadline'].map((k,i)=>btn(['录入成绩','更新进度','发布提醒'][i],k,'','primary')),btn('同步教务或申请','sync')):'')+
   (role('student')?actions(btn('刷新教务日期','pull','SIS'),btn('刷新申请进度','pull','CRM')):'')+section('考试成绩',list(D.grades,x=>row(x,care()?edit(x,'grade'):'',care()?tag(x.owner):'')))+section('申请与签证',listWrap(D.progress))+section('重要日期',listWrap(D.deadlines,x=>role('student')&&x.due>=B.day?btn('设置提醒','reminder',x.rid):''))
 }else if(view==='help'){
  html=(care()&&D.care?carePanel65(D.care):'')+actions(role('student')&&btn('申请请假','leave','','primary'),btn('提交反馈','complaint'),role('student')&&btn('记录心情','mood'))+
  (role('student')||care()?section('请假记录',listWrap(D.leave,x=>care()&&x.state==='待审批'?btn('审批','approve',x.rid):'')):'')+
  section('意见与投诉',list(D.complaint,x=>row(x,actions(x.state==='待处理'&&x.owner===B.user&&edit(x,'complaint'),care()&&['待处理','处理中','重新打开'].includes(x.state)&&btn('处理','reply',x.rid),x.state==='待评价'&&x.owner===B.user&&btn('评价','rate',x.rid)),(x.star?tag(x.star+' 分'):'')+tag(x.category)+tag(x.summary))))+(role('student')?reminder65()+section('我的心情',list(D.mood,x=>row(x))):'')
 }else if(view==='events'){
  const events=[...D.events].sort((a,b)=>Number(a.due<B.day)-Number(b.due<B.day)||a.due.localeCompare(b.due))
  const eventNav=''
  html=(sales()?btn('发布活动','activity','','primary'):'')+section('活动日历',list(events,x=>eventCard(x,(!emp()&&x.due>=B.day&&x.joined<x.cap?btn(guest()?'登录后报名':'报名参加',guest()?'login':'book',x.rid,'primary'):'')+(!emp()&&x.due>=B.day&&x.joined>=x.cap?tag('已满员'):''),tag(x.joined+' / '+x.cap+' 人')),'目前没有开放的活动。')+eventNav)+section(sales()?'报名名单':'我的报名',list(D.bookings,x=>row(x,x.state==='已报名'&&x.owner===B.user?btn('取消报名','cancel',x.rid):'',emp()?tag(x.owner):'')))
 }else if(view==='orders'){
  html=(!emp()||sales()&&!role('admin')?btn('新建办理','order','','primary'):'')+section('业务进度',list(D.orders,x=>row(x,actions(x.state==='办理中'&&(x.next==='客户验收'?x.owner===B.user:boss()||x.teacher===B.user||x.handler===B.user)&&btn(x.next,'advance',x.rid,'primary'),role('finance','admin')&&btn('新增分项费用','fee',x.rid)),tag(emp()?x.rid:'')+tag(x.group)+tag('待办 '+x.next)+tag(x.owner)+x.history.map(t=>'<p>'+E(t.date+' · '+t.title+'　'+t.detail)+'</p>').join(''))))
  const money=x=>E([x.year,x.currency,x.amount,'有效期至 '+x.due,x.result].filter(Boolean).join('　'))
  if(D.standards.length)html+=section('费用审批',list(D.standards,x=>row(x,boss()&&x.state==='待审核'&&x.author!==B.user?btn('审核发布','publishfee',x.rid):'',money(x))))
  html+=section('已审核费用',list(D.fees,x=>row(x,role('finance','admin')&&x.state==='待核验'?btn('记录核验','verifyfee',x.rid):'',money(x))),'仅展示审核后的分项标准。缴费由人工核验，平台不收款。')
 }else if(view==='reports'){
  let curr=report||D.reports[0];report=curr
  let today=new Date(B.day+'T00:00:00Z'),week=new Date(today-6*86400000).toISOString().slice(0,10)
  const kinds=['综合报告','客户经营分析','员工日报','员工周报','学生关怀周报','投诉处理周报']
  const current=curr?.kind||kinds[0]
  html=section('选择报告',actions(...kinds.slice(1).map(k=>btn(k,'template',k,k===current?'primary':'minor')))+
   form('report',input('kind','自定义报告',[current,...kinds.filter(k=>k!==current)])+input('start','开始日期','date',curr?.start||week)+input('end','结束日期','date',curr?.end||B.day),'生成报告')+actions(btn('今天综合报告','today'),btn('近七日综合报告','week')),'快捷模板以今天为截止日。自定义日报取指定结束日，周报取截至当日的七天。')+
  salesSummary(curr)+reportChart(curr)+(curr?section(curr.title,'<p>'+E(curr.detail)+'</p>'+curr.sections.map(table).join('')+actions(btn('导出 CSV','csv'),btn('打印报告','print')),kinds.slice(0,2).includes(current)?'按线索创建日分组，各期以当期结束日为统计截止。签约率为签约数除以新增数。':'本次下载和打印仅包含当前报告。'):'')+
  subscriptionsPanel(kinds)+section('匹配权重',btn('按转化率生成建议','weights')+listWrap(D.weights,x=>x.state!=='生效'?btn('审核启用','weights',x.rid):''),'依次为学历、年龄或路径、语言或专业和本人意向。样本不足 30 条时保留原权重。')
 }else if(view==='admin'){
  html=adminBody()
 }
 return html
}
function dialogFor(op,id){
 let text='',extra='',name='',body='',student=input('student','学员账号'),status=v=>input('status','处理结论',v)
 let person=()=>input('phone','手机号','tel','',!guest())+check('consent','已获授权，同意顾问联系')
 if(op==='prospect'){name='预约顾问回访';const opts=[...new Set([...B.countries,...B.projects.map(p=>p.title),...(B.projects.map(p=>p.country).filter(Boolean))])].filter(Boolean);body=id?check('confirm','已核实研判信息和项目方向'):input('interest','咨询方向',opts)+input('channel','了解渠道','text','站内咨询')+input('detail','补充说明','area',draft,true)+voice();body+=(emp()?input('alias','客户称呼','text','',true)+(!id?btn('提取客户字段','parse-note','prospect'):''):'')+person();text='确认并通知顾问'}
 if(op==='recheck'){name='更正并重新评估';body=input('text','请重新填写完整条件，提交后将替换本次提取结果','area')}
 if(op==='message'){name='发给 '+id;body=detail('站内消息，请勿填写个人敏感信息')}
 if(op==='follow'){name='跟进客户';body=detail('本次记录')+voice()+input('due','下次提醒，可不填','date','',true)}
 if(op==='leadedit'){name='更新咨询方向';body=input('title','咨询方向',[...new Set([D.leads?.find(x=>x.rid===id)?.title,...B.countries,...B.projects.map(p=>p.title),...(D.leads||[]).map(x=>x.title)].filter(Boolean))])}
 if(op==='finish'){name='变更线索状态';body=status(['签约','流失','已归档'])+detail('依据或原因')}
 if(op==='leave'){name='申请请假';body=date('请假日期')+detail('请假时段与原因')}
 if(op==='mood'){name='记录心情';body='<p>仅本人可查看原记录。出现紧急情况时，系统会通知辅导老师介入。</p>'+detail('今天感觉如何')}
 if(op==='complaint'){name='意见与投诉';body=(role('care')?input('student','负责的学员账号'):role('manager')?input('student','代录学员账号，可留空','text','',true):'')+detail('反馈内容',draft)}
 if(op==='approve'){name='审批请假';body=status(['批准','驳回'])+detail('回复')}
 if(op==='reply'){name='处理反馈';body=status(['处理中','待评价'])+detail('处理说明')}
 if(op==='rate'){name='评价处理结果';body=input('star','满意度',['5','4','3','2','1'])}
 if(op==='intervene'){name='人工服务';body=detail('向当事人回复');extra='data-kind="'+(B.alerts.some(x=>x.rid===id)?'alert':'handoff')+'"';op='close'}
 if(op==='grade'||op==='progress'||op==='deadline'){name={grade:'登记成绩',progress:'更新申请进度',deadline:'截止提醒'}[op];body=student+fieldTitle('事项或科目')+detail('具体信息',draft)+(op==='deadline'?date():'')}
 if(op==='edit'||op==='remove'){
  const [kind,rid]=id.split(':');id=rid;extra='data-kind="'+kind+'"';name=op==='edit'?'编辑记录':'确认归档'
  body=op==='edit'?detail('具体信息',D[kind==='grade'?'grades':kind].find(x=>x.rid===id).detail):'<p>归档后，该记录将从列表移除。</p>'
 }
 if(op==='activity'){name='新建活动';body=fieldTitle('活动名称')+choose65('image','活动宣传图',[['open','开放日宣传图'],['lecture','升学讲座宣传图'],['lab','实践体验营宣传图']])+date()+input('time','开始时间','time','14:00')+input('location','地点或线上平台')+input('cap','名额','number','20')+detail('活动说明')}
 if(op==='order'){name='新建业务办理';body=(sales()?input('student','客户账号'):'')+input('group','业务方向',[...new Set([id,'国际教育','智慧教育','素质教育','科技赛事','实体教育'].filter(Boolean))])+fieldTitle('办理事项');id=''}
 if(op==='advance'){const x=D.orders.find(y=>y.rid===id);name=x.next;extra='data-step="'+x.step+'"';body=detail('办理信息及结果')+(['排课','考勤','确认行程','现场签到'].includes(name)?date():'')}
 if(op==='fee'){name='录入费用';body=fieldTitle('收费项目')+input('amount','金额','number')+input('currency','币种',['CNY','EUR','SGD'])+input('year','学年')+date('有效期至')}
 if(op==='verifyfee'){name='人工核验';body=status(['核验通过','需复核'])}
 if(op==='destination_draft'){name='新增留学项目 · 先提交审核';body=input('country','目的地',D.availableCountries)+input('majors','专业，使用逗号分隔')+input('backgrounds','可咨询学历，例 高中毕业，本科毕业')+detail('项目介绍')+input('source','依据及审核版本')+input('until','有效期至','date')}
 if(op==='kb'){name='新增知识';body=fieldTitle()+input('scope','可见范围',['公共','员工','学员'])+detail('正文')+input('source','核准来源')+input('until','有效期至','date')}
 if(op==='reminder'){name='设置提醒';body=date('提醒日期，最晚为截止当天')}
 if(op==='sync'){name='同步本人授权范围内的数据';body=student+input('source','目标来源',['SIS','CRM'])}
 if(op==='account'){name='开通账号';body=input('name','账号，英文小写开头')+fieldTitle('显示名称')+input('password','初始密码，8–100 位且含字母和数字','password')+choose65('role','角色',Object.entries(D.roles),'请选择身份')+input('team','部门')+input('special','擅长方向')+choose65('teacher','学员的辅导老师（仅学员需要）',[['','非学员无需选择'],...D.teachers.map(x=>[x.name,x.title+' · '+x.name])])}
 if(name){pop(name,form(op,body,text||'确认提交',id,extra));return true}
 return false
}

function csvCell(v){
 if(typeof v==='number'&&Number.isFinite(v))return String(v)
 let t=String(v??'')
 if(/^[\s\u0000-\u001f]*[=+@-]/.test(t)||/^[\t\r\n]/.test(t))t="'"+t
 return '"'+t.replaceAll('"','""')+'"'
}
function download(){
 const text=report.sections.map(t=>t.map(row=>row.map(csvCell).join(',')).join('\r\n')).join('\r\n\r\n')
 const link=document.createElement('a');link.href=URL.createObjectURL(new Blob(['\ufeff'+csvCell(report.title)+'\r\n'+csvCell(report.detail)+'\r\n\r\n'+text],{type:'text/csv;charset=utf-8'}));link.download=(report.kind||'综合报告')+'-'+(report.end||B.day)+'.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),2000)
}
const visitKey=()=>'mx-visits-'+(B.user||'visitor')
function recordVisit(action){
 const key=visitKey()
 try {
  const raw=localStorage.getItem(key)
  let previous=null
  try {previous=JSON.parse(raw)} catch {}
  const result=visitStep(previous,Date.now(),action)
  localStorage.setItem(key,JSON.stringify(result.state))
  return result.invite
 } catch {return false}
}
function invite(){
 if(!emp() && recordVisit('visit')){
  pop('欢迎回来','<p>愿意让顾问继续跟进吗？留下手机号后，顾问可以就你的问题回访。跳过不影响继续咨询。</p>'+actions(btn('暂不需要','decline'),btn('预约回访','prospect','','primary')))
 }
}
function rememberFlag(key){recordVisit(key==='has'?'contact':'decline')}
async function render(page,top=true){
 const started=performance.now(),n=++seq
 if(!B.role)B=await api('base')
 if(n!==seq)return
 const key=pages().includes(page)?page:(wxMode&&pages().includes('chat')?'chat':pages()[0])
 header()
 const remote=!['home','catalog','inbox','chat'].includes(key)
 if(remote)main.innerHTML='<p class="empty">正在读取…</p>'
 let path=key==='cohort'&&sampleMode?'cohort?batch=sample':key==='leads'?'leads?size=10&part='+crmPart+'&page='+crmPage+'&batch='+encodeURIComponent(leadFilter):key==='assess'?key+'?size=10&page='+assessmentPage+'&batch='+encodeURIComponent(selectedBatch):key==='reports'?key+'?brief=true':key
 let data=remote?await api(path):{}
 if(n!==seq)return
 D=data;view=key;header()
 if(location.hash!=='#'+key)history.pushState({},'','#'+key)
 let title=view==='assess'&&!emp()?'升学评估':view==='chat'&&emp()?'员工助手':labels[view]
 document.body.dataset.page=key
 if(wxMode){
  document.body.classList.add('wx-mode')
  let dock=document.getElementById('wx-dock')
  if(!dock){dock=document.createElement('div');dock.id='wx-dock';dock.setAttribute('role','navigation');dock.setAttribute('aria-label','微信快捷入口');document.body.append(dock)}
  dock.innerHTML=[['chat','助手'],pages().includes('assess')?['assess','升学评估']:['help','反馈'],['inbox','消息']].map(([to,label])=>go(to,label,key===to?'current':'plain')).join('')
 }
 document.title=title+' · 镁学服务'
 const content=({home:hero,catalog,assess:assessment,chat:assistant,inbox}[key]||work)()
 main.innerHTML=(view==='home'?'':`<div class="intro"><div><span class="over">MEIXUE　/　${E(B.label)}</span><h1>${title}</h1></div>${view!=='chat'?go('chat','打开助手　↗'):go('inbox','查看回复')}</div>`)+content
 enhanceNow()
 activity.page(key,started)
 if(top)window.scrollTo(0,0)
 if(emp()&&!$('.menu').offsetWidth)$('nav .current')?.scrollIntoView({block:'nearest'})
 if(view==='chat'){let box=$('#log');box.scrollTop=box.scrollHeight;invite()}
 if(view!=='chat')draft=''
}
async function base64(file){
 if(file.size>6291456)throw Error('请使用 6 MB 以内的文件')
 return new Promise((resolve,reject)=>{let f=new FileReader();f.onload=()=>resolve(f.result.split(',')[1]);f.onerror=()=>reject(Error('文件无法读取'));f.readAsDataURL(file)})
}
async function submit(op,d={}){
 if(busy)return
 busy=true;document.body.classList.add('busy');main.inert=true
 try{
  if(op==='chat'){
   if(guest())d.memory=localMem()
   draft=''
  }
  if(op==='intake')d.brief=true
  if(op==='offer_create'){
   const form=modal.querySelector('form[data-op=offer_create]')
   try{
    const owner=await api('profile')
    if(!form?.isConnected||!modal.open)return
    if(owner.account!==B.user||owner.role!==B.label){location.replace(location.pathname);return}
   }catch(err){
    if(err.status!==401&&err.status!==403)throw err
    pauseOffer()
    return
   }
  }
  if(op==='login'&&pausedOffer)d.name=pausedOffer.account
  let res
  try{res=await api(op,d)}
  catch(err){
   if(op==='offer_create'&&err.status===401){pauseOffer();return}
   throw err
  }
  if(op==='login'&&pausedOffer){
   modal.querySelector('[name=password]').value=''
   modal.querySelector('[name=otp]').value=''
   await resumeOffer()
   return
  }
  if(op==='offer_create'){
   modal.close()
   offerFilter=''
   offerPage=1
   try{
    await render('offers',false)
    toast('院校版本已提交，等待另一位主管或管理员复核')
   }catch{
    pop('已提交，待复核','<p>院校版本已保存，列表暂时无法刷新。请稍后查看版本记录，无需重复提交。</p>')
   }
   return
  }
  if(op==='shortcut_start'){
   if(modal.open&&modal.querySelector('.pair-setup')){
    pop('临时中转已开启',pairingDetails(res)+shortcutHelp()+btn('已保存配对码','close','','primary'))
    modal.scrollTop=0
   }
   await render('admin',false)
   return
  }
  if(op==='profile_save'||op==='phone_change'){
   if(modal.open&&modal.querySelector('.self-panel'))profileSummary(res,op==='phone_change'?'手机号已更新':'个人资料已保存')
   else toast('资料已更新')
   return
  }
  if(modal.open)modal.close()
  if(op==='password_change'){
   activity.flush()
   try{sessionStorage.setItem('mx.pwd-notice','1')}catch{}
   location.replace(location.pathname)
   return
  }
  if(op==='register'){
   pop('申请已提交','<p>'+E(res.message)+'</p>'+actions(btn('返回登录','login','','primary')))
   return
  }
  if(result65(op,res))return
  if(['login','logout'].includes(op)){crmPage=1;eventPage=1;offerFilter='';offerPage=1;crmPart='leads';sampleMode=false;shown.clear();countryFilter='';leadFilter='';B={};D={};chat=[];latest=[];draft='';report=null;selectedBatch='';assessmentPage=1;adminTab='overview';await render(op==='login'&&location.hash==='#wechat'?'chat':'');urgentAlert();return}
  if(op==='chat'){
   if(role('student'))B=await api('base')
   let page=res.page
   if(['daily','prospect','grade','complaint'].includes(page)&&res.answer.includes('草稿')){
    draft=d.text
    if(page==='daily')draft=(await api('parse_note',{kind:page,text:d.text})).detail
    page='draft-'+page
   }
   chat.push({text:d.text,mine:true},{text:res.answer,page,refs:res.sources,proposal:res.proposal,note:page?.startsWith('draft-')?draft:'',offer:res.offer,activities:res.activities,question:d.text})
   if(guest()&&res.memory)localStorage.setItem('mx-interest',JSON.stringify({title:res.memory,until:Date.now()+7*86400000}))
  }
  if(op==='forget'){localStorage.removeItem('mx-interest');chat=[];draft=''}
  if(op==='book'&&view==='chat'){
   for(const m of chat)for(const a of m.activities||[])if(a.id===d.id)a.available=false
   chat.push({text:'已报名，可在活动页查看或取消。',page:'events'})
  }
  if(op==='prospect'){rememberFlag('has');draft=''}
  if(op==='intake'){latest=res.items;selectedBatch=res.batch||'';assessmentPage=1}
  if(op==='report'||op==='report_open')report=res
  if(op==='schedule_run')report=null
  if(op==='knowledge_search'){
   pop('检索结果',list(res.items,x=>row(x,'',tag(x.scope)+tag(x.source)),'没有可用资料，请核对可见范围、有效期和发布状态。')+btn('重新查询','knowledge_search'))
   return
  }
  if(op==='analysis'){pop('匹配分析','<p>'+E(res.message)+'</p>');return}
  if(op==='contact'){pop('仅限本次授权联系','<p>'+E(res.message)+'</p>');return}
  if(op==='speak'){const bytes=Uint8Array.from(atob(res.audio),c=>c.charCodeAt(0)),url=URL.createObjectURL(new Blob([bytes],{type:B.demo?'audio/wav':'audio/mpeg'}));let a=new Audio(url);a.onended=()=>URL.revokeObjectURL(url);await a.play();return}
  if(!['intake','report','recheck','chat'].includes(op))B=await api('base')
  await render(view,false)
  if(op==='intake')$('.comparison')?.scrollIntoView({block:'center'})
  if(op!=='chat')toast(op==='intake'?'已生成 '+res.count+' 份研判报告':res.message||'操作已完成')
 }finally{busy=false;main.inert=false;document.body.classList.remove('busy')}
}
function error(e){
 activity.queue('failure','operation')
 console.warn(e.message)
 if(modal.open){let p=modal.querySelector('.error')||document.createElement('p');p.className='error';p.textContent=e.message;modal.append(p)}
 else {toast(e.message);if(main.textContent.includes('正在读取')||!B.role)main.innerHTML='<p class="empty">暂时无法读取。'+btn('重试','refresh')+'</p>'}
}
document.addEventListener('submit',async e=>{
 e.preventDefault()
 const f=e.target,op=f.dataset.op,d=Object.fromEntries(new FormData(f))
 if(op==='offer_create'){
  if(f.dataset.sending||busy)return
  f.dataset.sending='1'
  f.querySelector('.primary').disabled=true
 }
 try{
  if(op==='account'&&d.role==='student'&&!d.teacher)throw Error('请为学员指定辅导老师')
  if(op==='register'){
   if(d.password!==d.confirm)throw Error('两次密码输入不一致')
   if(!/^(?=.*[A-Za-z])(?=.*\d).{8,100}$/.test(d.password||''))throw Error('密码须为 8–100 位，且同时包含字母和数字')
   d.phone=(d.phone||'').trim();d.code=(d.code||'').trim()
   if(!PHONE_RE.test(d.phone))throw Error('请输入有效的 11 位手机号')
   if(!/^\d{6}$/.test(d.code))throw Error('请输入 6 位短信验证码')
   delete d.confirm
  }
  if(f.dataset.id)d.id=f.dataset.id
  if(f.dataset.kind)d.kind=f.dataset.kind
  if(f.dataset.step)d.step=Number(f.dataset.step)
  for(const c of f.querySelectorAll('[type=checkbox]'))d[c.name]=c.checked
  if(op==='offer_create'&&d.picture){
   if(d.picture.size>3*1024*1024)throw Error('图片最大 3 MB')
   if(d.picture.size)d.picture=await base64(d.picture)
   else delete d.picture
  }
  if(d.file){
   if(d.file.size){if(d.text?.trim())throw Error('请任选上传或粘贴一种方式');d.name=d.file.name;d.base64=await base64(d.file)}
   else if(!d.text?.trim())throw Error('请上传文件或填写客户信息')
   delete d.file
  }
  if(f.closest('.self-panel'))profilePayload(f,d)
  if(op==='offer_create'&&(!modal.open||!f.isConnected))return
  await submit(op,d)
 }catch(err){error(err)}
 finally{
  if(op==='offer_create'){
   delete f.dataset.sending
   f.querySelector('.primary').disabled=false
  }
 }
})
async function speechFile(raw){
 if(!B.demo)return raw
 const ctx=new OfflineAudioContext(1,1,16000)
 const pcm=await ctx.decodeAudioData(await raw.arrayBuffer())
 const n=Math.min(960000,pcm.length),buffer=new ArrayBuffer(44+2*n),out=new DataView(buffer)
 function word(i,s){for(let j=0;j<s.length;j++)out.setUint8(i+j,s.charCodeAt(j))}
 word(0,'RIFF');out.setUint32(4,36+2*n,true);word(8,'WAVEfmt ')
 out.setUint32(16,16,true);out.setUint16(20,1,true);out.setUint16(22,1,true)
 out.setUint32(24,16000,true);out.setUint32(28,32000,true);out.setUint16(32,2,true);out.setUint16(34,16,true)
 word(36,'data');out.setUint32(40,2*n,true)
 const samples=pcm.getChannelData(0)
 for(let i=0;i<n;i++)out.setInt16(44+2*i,32767*Math.max(-1,Math.min(1,samples[i])),true)
 return new Blob([buffer],{type:'audio/wav'})
}
async function mic(t){
 if(rec?.state==='recording'){rec.stop();return}
 const target=t.closest('form').querySelector('textarea'),stream=await navigator.mediaDevices.getUserMedia({audio:true})
 let parts=[];try{rec=new MediaRecorder(stream)}catch(e){stream.getTracks().forEach(x=>x.stop());throw e}
 const recorder=rec
 rec.ondataavailable=e=>parts.push(e.data)
 rec.onstop=async()=>{
  stream.getTracks().forEach(x=>x.stop());clearTimeout(timer);t.textContent='语音输入'
  try{const ans=await api('voice',{base64:await base64(await speechFile(new Blob(parts,{type:recorder.mimeType}))),format:B.demo?'audio/wav':recorder.mimeType});target.value+=ans.text}catch(e){error(e)}
 }
 rec.start();t.textContent='结束录音';timer=setTimeout(()=>{if(rec.state==='recording')rec.stop()},60000)
}
document.addEventListener('click',async e=>{
 const t=e.target.closest('button[data-act],.notify-item[data-act]');if(!t||busy)return
 let {act:a,id=''}=t.dataset
 try{
  if(a==='offer-filter'||a==='offer-page'){
  if(a==='offer-filter'){offerFilter=id;offerPage=1}else offerPage=Number(id)
   await render('offers',a==='offer-page')
   document.querySelector('[data-act=offer-filter][aria-pressed=true]')?.focus({preventScroll:true})
   return
  }
  if(a.startsWith('avatar-'))return
  if(['profile','profile-avatar','profile-edit','profile-phone','profile-password'].includes(a)){await openProfile(a,t);return}
  if(a==='login'||a==='register'){entry(a);return}
  if(a==='assign'||a==='reject'){assignAccount(id,a==='reject');return}
  if(knowledgeDialogs(a))return
  if(a==='menu'){$('.menu').setAttribute('aria-expanded',$('nav').classList.toggle('open'));return}
  if(a==='close'&&pausedOffer){abandonOffer();return}
  if(a==='close'||a==='decline'){modal.close();if(a==='decline')rememberFlag('declined');return}
  if(a==='go'||a==='open-draft'){
   if(id==='review'||id==='relay'){adminTab=id;id='admin'}
   if(a==='open-draft'){const item=chat[Number(id)];id=item.page;draft=item.note}
   modal.close()
   if(id.startsWith('draft-')){const op=id.slice(6);if(op!=='daily'){
     dialogFor(op,'')
     if(op==='prospect'&&sales()&&draft)modal.querySelector('[data-act=parse-note]')?.click()
     return
    }id='daily'}
   await render(id);return
  }
  if(a==='refresh'){B={};await render(view||location.hash.slice(1));return}
  if(a==='notice-open'||a==='task-open'){
   const item=a==='notice-open'?B.notices?.find(x=>x.rid===id):B.tasks?.find(x=>x.rid===id)
   if(!item)return
   let target=pages().includes(item.topic)?item.topic:noticeTarget(item)
   if(!pages().includes(target))target='inbox'
   if(target==='admin')adminTab='review'
   if(a==='notice-open'&&item&&item.state==='未读'){await api('close',{id,kind:'notice'});B=await api('base')}
   if(target==='inbox'){header();pop(item.title||'待办详情','<p>'+E(item.detail||item.title)+'</p>'+actions(item.due&&tag(item.due),a==='task-open'&&btn('完成待办','taskdone',id,'primary')));if(view==='inbox')await render(view,false);return}
   await render(target);return
  }
  if(a==='admin-tab'){adminTab=id;await render('admin');return}
  if(['shortcut_config','shortcut_stop','shortcut_confirm'].includes(a)){await shortcutAction(a,id);return}
  if(['sms_preview','sms_confirm','sms_cancel','locate','paste-text','jump-latest'].includes(a)){await extraAction(a,id,t);return}
  if(a==='sms-code'){await sendSms(t);return}
  if(a==='mic'){await mic(t);return}
  if(a==='pull'){await submit('sync',{source:id});return}
  if(a==='parse-note'){
   const f=t.closest('form'),values=await api('parse_note',{kind:id,text:f.elements.detail.value})
   for(const [k,v] of Object.entries(values))if(v&&f.elements[k]){const el=f.elements[k];if(el.tagName==='SELECT'&&![...el.options].some(x=>x.value===v))el.add(new Option(v,v));el.value=v}
   toast('已整理，请核对后提交');return
  }
  if(a==='print'){if(view==='reports')await api('report_download',{id:report.rid});let block=t.closest('.comparison');block?.classList.add('printing');window.print();block?.classList.remove('printing');return}
  if(a==='batch-page'||a==='batch-reset'){
   if(a==='batch-reset')selectedBatch=''
   assessmentPage=a==='batch-reset'?1:Number(id)
   await render('assess',false);document.querySelector('.comparison')?.scrollIntoView({block:'center'});return
  }
  if(a==='csv'){report=await api('report_download',{id:report.rid});download();return}
  if(a==='template'){await submit('report',{kind:id,start:new Date(new Date(B.day+'T00:00:00Z')-518400000).toISOString().slice(0,10),end:B.day});return}
  if(a==='country'){
   countryFilter=id
   const fragment=document.createElement('div')
   fragment.innerHTML=catalog()
   const current=main.querySelector('.countries')
   current.nextElementSibling.nextElementSibling?.matches('.feed-pager')&&current.nextElementSibling.nextElementSibling.remove()
   current.nextElementSibling.replaceWith(fragment.lastElementChild)
   current.replaceWith(fragment.querySelector('.countries'))
   wireFeeds()
   main.querySelector('[data-act=country][aria-pressed=true]')?.focus({preventScroll:true});return
  }
  if(a==='lead-country'){crmPage=1;leadFilter=id;await render('leads',false);return}
  if(a==='choose-country'){
   await render('assess');const select=main.querySelector('[name=destination]')
   select.value=id;select.focus();return
  }
  if(a==='order-project'){
   const p=B.projects.find(x=>x.rid===id)
   if(p){dialogFor('order',p.group);modal.querySelector('[name=title]').value=p.title}
   return
  }
  if(a==='ask'){draft='我想了解'+id+'，有哪些要求？';await render('chat');return}
  if(a==='personal'){await submit('chat',{text:chat[Number(id)]?.question||'学历提升建议',personal:true});return}
  if(a==='proposal'){let p=chat[Number(id)]?.proposal;if(p){if(p.op==='custom_reminder'){pop('核对提醒',form('custom_reminder','<p>'+E(p.summary)+'</p>'+input('title','提醒事项','text',p.title)+input('due','提醒日期','date',p.due)+input('time','提醒时间','time',p.time),'确认创建'))}else{pop('核对办理信息',form(p.op,'<p>'+E(p.owner+' · '+p.summary)+'</p>'+input('status','拟处理结果',[p.status])+detail('给学员的回复'),'确认办理',p.id))}}return}
  if(a==='quick'){await submit('chat',{text:id});return}
  if(a==='speak'){await submit('speak',{text:id});return}
  if(a==='today'||a==='week'){await submit('report',{end:B.day,start:a==='today'?B.day:new Date(new Date(B.day+'T00:00:00Z')-518400000).toISOString().slice(0,10)});return}
  if(a==='notice'||a==='taskdone'){await submit('close',{id,kind:a==='notice'?'notice':'task'});return}
  if(await more65(a,id))return
  if(dialogFor(a,id))return
  if(['unsubscribe','cancel','publish','publishfee','withdraw','send','claim','submit','weights','logout'].includes(a)){pop('确认操作',form(a,'<p>'+E(t.textContent)+'，确认继续吗？</p>','确认',id));return}
  await submit(a,id?{id}:{})
 }catch(err){error(err)}
})
window.onpopstate=()=>render(location.hash.slice(1)).catch(error)
const shown=new Set()
function urgentAlert(){
 if(modal.open)return
 const item=B.alerts?.find(x=>x.state==='待介入'&&!shown.has(x.rid))
 if(item){shown.add(item.rid);pop('请及时介入','<p>'+E([item.level,item.title].filter(Boolean).join(' · '))+'</p>'+btn('接手并回复','intervene',item.rid,'primary'))}
}
async function poll(){
 if(!B.role||busy||document.hidden||modal.open)return
 try{
  const user=B.user,base=await api('base');if(busy||user!==B.user)return
  if(modal.open)return
  if(base.user!==user){location.reload();return}
  const changed=B.notices[0]?.rid!==base.notices[0]?.rid||B.waiting!==base.waiting||B.tasks.length!==base.tasks.length||B.notices.filter(x=>x.state==='未读').length!==base.notices.filter(x=>x.state==='未读').length
  const avatarChanged=B.avatar!==base.avatar
  B=base
  if(avatarChanged&&!changed)header()
  urgentAlert()
  if(changed){header();if(view==='inbox'&&!$('form :focus'))await render('inbox',false);else toast('有新消息，请查看待办')}
 }catch{}
}
render(location.hash.slice(1)).then(()=>{
 try{
  if(guest()&&sessionStorage.getItem('mx.pwd-notice')){
   sessionStorage.removeItem('mx.pwd-notice')
   entry('login')
   modal.querySelector('h2').textContent='密码已修改，请重新登录'
  }
 }catch{}
 urgentAlert()
}).catch(error)
setInterval(poll,12000)
