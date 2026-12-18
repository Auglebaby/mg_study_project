// The two server lists use the same ten-row window as local collections.
const pageSize=10
const feedState=new Map()
let pageObserver
function stopFeeds(){
 pageObserver?.disconnect()
 feedState.clear()
}
function wireFeeds(){
 stopFeeds()
 const narrow=mobile()
 if(narrow&&'IntersectionObserver' in window){
  pageObserver=new IntersectionObserver(entries=>{
   for(const e of entries)if(e.isIntersecting&&e.target.isConnected&&!busy)advanceFeed(e.target,1)
  },{rootMargin:'0px 0px 90px'})
 }
 const mount=(host,nodes,remote='')=>{
  if(!remote&&nodes.length<=pageSize)return
  const slot=document.createElement('div')
  slot.className='feed-pager'
  const anchor=document.createComment('items')
  nodes.at(-1)?.after(anchor)
  if(host.tagName==='TBODY')host.closest('.table').after(slot)
  else if(host.classList.contains('programs'))host.after(slot)
  else if(remote)host.append(slot)
  else anchor.after(slot)
  feedState.set(slot,{nodes,host,remote,anchor,index:0,narrow})
  if(remote){
   slot.innerHTML=btn('继续加载 ↓','list-load')
   pageObserver?.observe(slot)
  }else drawFeed(slot,0)
 }
 for(const host of main.querySelectorAll('section,.admin-card,details,.programs,tbody,.audit-history,main>div.pair>div')){
  if(host.closest('#log')||host.querySelector(':scope>.feed-pager'))continue
  const nodes=[...host.children].filter(n=>n.matches('article,.program,.comparison,.doc65,tr:not(:first-child)'))
  const type=view==='leads'&&nodes.some(n=>n.matches('article'))?'leads':view==='assess'&&nodes.some(n=>n.matches('.comparison'))&&!guest()?'assess':''
  if(type){
   if(narrow&&(type==='leads'?crmPage*10<D.totals[crmPart]:D.more))mount(host,nodes,type)
  }else mount(host,nodes)
 }
}
function drawFeed(slot,index){
 const {nodes,anchor,narrow}=feedState.get(slot),n=Math.ceil(nodes.length/pageSize)
 if(index<0||index>=n)return
 feedState.get(slot).index=index
 if(!narrow||!index)for(const item of nodes)item.remove()
 anchor.before(...nodes.slice(index*pageSize,(index+1)*pageSize))
 if(narrow){
  pageObserver?.unobserve(slot)
  slot.innerHTML=index+1<n?btn('继续加载 ↓','list-load'):''
  slot.hidden=index+1>=n
  if(!slot.hidden)pageObserver?.observe(slot)
 }else slot.innerHTML=actions(index>0&&btn('上一页','list-page','-1'),tag((index+1)+' / '+n+' · 共 '+nodes.length+' 条'),index+1<n&&btn('下一页','list-page','1'))
}
async function advanceFeed(slot,delta){
 const state=feedState.get(slot)
 if(!state||state.loading)return
 if(!state.remote){
  drawFeed(slot,state.index+delta)
  if(!state.narrow)state.host.scrollIntoView({block:'start'})
  return
 }
 state.loading=true
 pageObserver?.unobserve(slot)
 const lead=state.remote==='leads',part=lead?crmPart:'items'
 const next=(lead?crmPage:assessmentPage)+1
 slot.textContent='加载中…'
 try{
  const data=await api(lead?'leads?size=10&part='+part+'&page='+next+'&batch='+encodeURIComponent(leadFilter):'assess?size=10&page='+next+'&batch='+encodeURIComponent(selectedBatch))
  if(!slot.isConnected||feedState.get(slot)!==state)return
  const seen=new Set(D[part].map(x=>x.rid))
  const rows=data[part].filter(x=>!seen.has(x.rid))
  const frag=document.createElement('template')
  frag.innerHTML=rows.map(lead?crmRow:comparison).join('')
  slot.before(frag.content)
  D[part].push(...rows)
  if(lead)crmPage=next
  else assessmentPage=next
  if(lead?next*10<data.totals[part]:data.more){
   slot.innerHTML=btn('继续加载 ↓','list-load')
   pageObserver?.observe(slot)
  }else slot.remove()
 }catch(e){slot.innerHTML=btn('重试加载 ↓','list-load');error(e)}
 finally{state.loading=false}
}
document.addEventListener('click',e=>{
 const node=e.target.closest('.feed-pager button')
 if(node)advanceFeed(node.closest('.feed-pager'),Number(node.dataset.id)||1)
})
matchMedia('(max-width:760px)').addEventListener('change',()=>{
 if(!busy&&view&&!modal.open&&!main.querySelector('form :focus')){
  if(view==='leads'||view==='assess'){crmPage=assessmentPage=1;render(view,false).catch(error)}
  else for(const [slot,state] of feedState){
   if(!state.remote){state.narrow=mobile();drawFeed(slot,0)}
  }
 }
})
function inboxBanner(){
 const unread=B.notices.filter(x=>x.state==='未读').length
 return '<div class="inbox-brief"><div><span>今日工作　 /　'+E(B.day)+'</span><h2>'+E(greeting65())+'</h2></div><div><b>'+unread+'</b> 未读消息</div><div><b>'+B.tasks.length+'</b> 待办事项</div>'+
 (B.waiting?go('review',B.waiting+' 个注册申请 ↗','gold'):'')+'</div>'
}
function remainingLabel(seconds) {
 if (!Number.isFinite(seconds) || seconds <= 0) return '已到期'
 const total=Math.ceil(seconds)
 if(total<60)return total+' 秒'
 return Math.floor(total/60)+' 分 '+String(total%60).padStart(2,'0')+' 秒'
}

function pairingDetails(x){
 const key=x.pairing?'<details class="pair-once"><summary>显示本次配对码 · 仅此一次</summary><code>'+E(x.pairing)+'</code><img alt="本次配对码，仅供本人 iPhone 扫描复制" src="data:image/png;base64,'+x.qr+'"><p>用 iPhone 相机扫码复制到快捷指令。请勿分享或上传截图。关闭后需重新配对才能再次查看。</p></details>':''
 return '<div class="pairing"><p>仅限接收号码 '+E(x.recipient)+'。本次连接剩余 '+E(remainingLabel(x.remaining))+'。</p>'+
  '<div class="pair-url">快捷指令请求地址<code>'+E(x.url)+'</code></div>'+
  '<a class="pair-cert" download="Meixue-Test.cer" href="data:application/pkix-cert;base64,'+x.certificate+'">下载本次测试证书</a>'+
  '<details><summary>比对证书 SHA-256 指纹</summary><code>'+E(x.fingerprint)+'</code><p>仅通过可信渠道传到自己的 iPhone。指纹不一致时不要开启信任。测试结束后请移除证书描述文件。</p></details>'+key+'</div>'
}

function shortcutHelp(){
 return '<details class="shortcut-help"><summary>如何配置 iPhone 快捷指令</summary>'+
 '<ol><li>两台设备连到同一可信 Wi-Fi。在「设置 → Wi-Fi → 当前网络 ⓘ」查看 iPhone 的 IPv4 地址。</li>'+
 '<li>开启临时配对后下载证书，在 iPhone 安装前比对指纹。进入「设置 → 通用 → 关于本机 → 证书信任设置」手动信任本次测试证书。</li>'+
 '<li>新建快捷指令，用「获取 URL 内容」向上方地址发送 POST。请求头 <b>X-MX-Pair</b> 填本次配对码，<b>X-MX-Action</b> 填 next。</li>'+
 '<li>将结果存为词典，只有 status 为 ready 时才继续。用「从菜单中选取」展示 phone、body 和线路 suffix，默认选取消。</li>'+
 '<li>选择继续时，用「发送信息」把 body 发给 phone，保留发送前的界面确认。请核对发信卡、号码和短信类型。</li>'+
 '<li>实际发送后手动选「已发送」。向同一地址再次 POST，保留配对码，X-MX-Action 填 sent，X-MX-ID 填第一步的 id。确定未发送时改填 cancel。</li></ol>'+
 '<p>发送结果不明时请回到电脑核对，避免重复发送。请勿设置自动确认。</p></details>'
}

function relayPanel(x){
 const pair=x.shortcut
 const setup=pair.enabled?pairingDetails(pair)+actions(btn('关闭临时中转','shortcut_stop')):actions(btn('开启临时配对','shortcut_config','','primary'))
 return section('iPhone 快捷指令',setup+shortcutHelp(),pair.enabled?'已开启 · 仅允许指定手机领取':'未开启 · 仅在可信 Wi-Fi 下临时连接 30 分钟')+
 section('发信卡尾号 '+E(x.suffix),actions(btn('刷新队列','admin-tab','relay'))+
 list(x.jobs,j=>row({title:(j.purpose==='profile'?'更换手机号 · ':'注册 · ')+j.label,
  detail:(j.claimed?'手机已领取 · ':j.opened?'电脑已预览 · ':'待发送 · ')+'剩余 '+remainingLabel(j.remaining)},
  actions(j.claimed?btn('核实已发送','shortcut_confirm',j.id):btn('核对并扫码','sms_preview',j.id,'primary'),btn('取消','sms_cancel',j.id))),'暂无待发送的验证码。'),
 '刷新查看当前状态。选择电脑扫码后，手机不再领取该任务。只有人工确认发送后，验证码才生效。')
}

async function shortcutAction(op,id){
 if(op==='shortcut_config'){
  const x=await api(op,{})
  const host=x.addresses.length?choose65('address','电脑的 Wi-Fi IPv4 地址',x.addresses.map(v=>[v,v]),x.addresses.length>1?'按 Windows Wi-Fi 属性选择地址':''):'<p>没有找到局域网 IPv4 地址，请先连接可信 Wi-Fi。</p>'
  const fields=host+input('peer','iPhone 的 Wi-Fi IPv4 地址')+
   '<label>允许接收的测试手机号<input type="tel" name="phone" required pattern="1[3-9][0-9]{9}" inputmode="numeric" maxlength="11" autocomplete="off"></label>'+
   '<label>管理员当前密码<input type="password" required name="current" autocomplete="current-password"></label>'+
   check('consent','仅在可信 Wi-Fi 中开启 30 分钟，收件人已同意测试。')+
   '<p class="muted">只在选定地址的 18787 端口提供短信任务，不更改系统防火墙。关闭后请移除测试证书。</p>'
  pop('连接 iPhone','<div class="pair-setup">'+(x.addresses.length?form('shortcut_start',fields,'生成证书并开启'):host)+'</div>')
 }else if(op==='shortcut_confirm'){
  if(confirm('请先在 iPhone 的信息记录中核实该短信已发送。确认后验证码立即生效，是否继续？'))await submit('sms_confirm',{id,sent:true})
 }else if(op==='shortcut_stop'&&confirm('关闭会取消手机已领取但未确认的任务。请先核对发送记录，确认关闭？')){
  await submit(op,{})
 }
}
let qrTimer
function clearRelay(){
 clearTimeout(qrTimer)
 if(!modal.open&&modal.querySelector('.sms-qr,.pair-setup,.pairing'))modal.replaceChildren()
}
modalSafe()
function modalSafe(){
 document.addEventListener('DOMContentLoaded',()=>{
  const dialog=document.querySelector('#modal')
  dialog.addEventListener('close',clearRelay)
  document.addEventListener('visibilitychange',()=>{if(document.hidden&&dialog.querySelector('.sms-qr')){dialog.close();clearRelay()}})
 })
}
async function extraAction(action,id,button){
 if(action==='jump-latest'){const box=$('#log');box.scrollTop=box.scrollHeight;return}
 if(action==='paste-text'){
  if(!navigator.clipboard?.readText){toast('请在输入框中长按粘贴');return}
  const field=$('form[data-op=chat] textarea')
  try{const text=await navigator.clipboard.readText();if(field.isConnected){field.value=(field.value+text).slice(0,1600);field.focus()}}
  catch{toast('未获得剪贴板权限，请手动粘贴')}
  return
 }
 if(action==='locate'){
  if(!navigator.geolocation){toast('此浏览器不支持定位，请输入城市名称');return}
  if(!confirm('仅在此设备显示大致坐标，不发送或保存。允许读取一次位置吗？'))return
  navigator.geolocation.getCurrentPosition(pos=>{
   const {latitude,longitude}=pos.coords
   pop('当前位置','<p>纬度 '+latitude.toFixed(2)+'，经度 '+longitude.toFixed(2)+'</p><p>来源为设备定位，仅本次显示。</p>')
  },()=>toast('未获得位置，可直接输入城市查询天气'),{timeout:8000,maximumAge:0})
  return
 }
 button.disabled=true
 try{
  if(action==='sms_preview'){
   const x=await api(action,{id})
   pop('在 iPhone 上确认发送','<div class="sms-qr"><p>请选用尾号 '+E(x.suffix)+' 的发信线路</p><img alt="仅供本次发送的收件号码与正文二维码" src="data:image/png;base64,'+x.qr+'"><p>收件人　'+E(x.phone)+'</p><p>'+E(x.body)+'</p><p>扫码只传递文本。请核对收件人，并在手机上点击发送。</p>'+btn('已在 iPhone 发送，启用验证码','sms_confirm',id,'primary')+'</div>')
   qrTimer=setTimeout(()=>{if(modal.querySelector('.sms-qr')){modal.close();clearRelay()}},Math.min(60,x.remaining)*1000)
  }else{
   const x=await api(action,action==='sms_confirm'?{id,sent:true}:{id})
   modal.close();clearRelay();toast(x.message);await render('admin',false)
  }
 }finally{button.disabled=false}
}
document.addEventListener('keydown',e=>{
 if(e.target.matches('.notify-item')&&['Enter',' '].includes(e.key)){e.preventDefault();e.target.click()}
 if(e.target.matches('form[data-op=chat] textarea')&&!e.isComposing&&e.key==='Enter'&&!e.shiftKey&&!mobile()){
  e.preventDefault();e.target.form.requestSubmit()
 }
})
document.addEventListener('change',e=>{
 if(e.target.matches('[name=image]'))updatePoster(e.target)
})
function updatePoster(input){
 if(!input)return
 let poster=input.closest('form').querySelector('.poster-preview')
 if(!poster){
  poster=document.createElement('img');poster.className='poster-preview';poster.alt='当前活动宣传图预览'
  input.closest('label').after(poster)
 }
 poster.src='/assets/event-'+input.value+'.svg'
}
document.addEventListener('focusout',e=>{
 const el=e.target
 if(el.matches('input[type=tel],input[type=email]')&&el.value&&el.validity.valid){
  el.classList.add('concealed')
  el.setAttribute('data-masked','true')
 }
})
document.addEventListener('focusin',e=>{
 if(e.target.matches('input.concealed')){e.target.classList.remove('concealed');e.target.removeAttribute('data-masked')}
})

document.addEventListener('change',e=>{
 const el=e.target
 if(!el.matches('input[name=picture]'))return
 const preview=el.nextElementSibling,file=el.files[0]
 preview.hidden=true;el.setCustomValidity('')
 if(!file)return
 if(file.size>3145728||!['image/jpeg','image/png','image/webp'].includes(file.type)){
  el.setCustomValidity('请选用 3 MB 以内的 JPG、PNG 或 WebP 图片');el.reportValidity();return
 }
 const reader=new FileReader()
 reader.onload=()=>{if(el.files[0]===file){preview.src=reader.result;preview.hidden=false}}
 reader.readAsDataURL(file)
})
