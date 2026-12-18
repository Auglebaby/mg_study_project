// Best effort even without storage. Batch content is immutable once delivery begins.
const activity=(()=>{
 const prefix='mx.audit.2.', memory=new Map()
 let current='',tag='',group=null,timer=null,active=false,delay=400
 const id=()=>Array.from(crypto.getRandomValues(new Uint8Array(16)),x=>x.toString(16).padStart(2,'0')).join('')
 const warn=()=>{const badge=document.getElementById('audit-state');if(badge)badge.hidden=false}
 function save(item){
  memory.set(item.batch,item)
  try{localStorage.setItem(prefix+item.batch,JSON.stringify(item))}
  catch{warn()}
 }
 function schedule(ms=350){
  if(timer===null)timer=setTimeout(()=>{timer=null;flush()},ms)
 }
 function queue(kind,name,elapsed=0,page=current){
  if(!group)group={batch:id(),tag,events:[]}
  group.events.push([kind,name,page,Math.min(3600000,Math.max(0,Math.round(elapsed))),Date.now()])
  save(group)
  if(group.events.length>=16)flush()
  else schedule()
 }
 function bind(next){
  if(!next||tag===next)return
  if(group&&!group.tag){group.tag=next;save(group)}
  group=null;tag=next
  schedule(50)
 }
 function restore(){
  try{
   for(const key of Object.keys(localStorage)){
    if(!key.startsWith(prefix))continue
    const raw=localStorage.getItem(key)
    if(!raw||raw.length>4096)continue
    let item
    try{item=JSON.parse(raw)}catch{warn();continue}
    if(!item||key!==prefix+item.batch||!/^[a-f0-9]{32}$/.test(item.batch)||!Array.isArray(item.events))continue
    if(!item.tag)item.tag=tag
    memory.set(item.batch,item)
   }
  }catch{warn()}
 }
 async function flush(){
  if(!tag||active)return
  group=null
  active=true
  let failed=false
  try{
   for(const [key,item] of [...memory]){
    if(!item.tag)item.tag=tag
    try{
     const res=await fetch('/api/ui_events',{method:'POST',keepalive:true,headers:{'Content-Type':'application/json','X-MX':'1'},body:JSON.stringify(item)})
     if(!res.ok||(await res.json()).accepted!==item.events.length){
      failed=true
      if(res.status===422||res.status===409)continue
      break
     }
     memory.delete(key)
     try{localStorage.removeItem(prefix+key)}catch{warn()}
    }catch{failed=true;break}
   }
  }finally{
   active=false
   delay=failed?Math.min(delay*2,30000):400
   if(failed)warn()
   if(memory.size)schedule(delay)
   else {const badge=document.getElementById('audit-state');if(badge)badge.hidden=true}
  }
 }
 window.addEventListener('online',flush)
 window.addEventListener('pageshow',flush)
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)flush()})
 restore()
 const known=new Set('shortcut_config shortcut_start shortcut_stop shortcut_confirm shortcut_guide profile profile_save avatar_save avatar_remove phone_change password_change profile-avatar avatar-pick avatar-save avatar-remove profile-edit profile-password profile-phone admin-tab notice-open task-open sms-code list-page list-load locate paste-text jump-latest sms_preview sms_confirm sms_cancel sms_send custom_reminder access_request access_review access_revoke account activity advance analysis apply_download apply_progress apply_revoke apply_share apply_start apply_upload approve book cancel case_add case_run channel_spend chat checkin_preview checkin_toggle claim close complaint contact daily deadline register account_review assign reject destination_draft edit fee finish follow forget grade intake kb knowledge_import knowledge_search leadedit leave login logout material_pack message mfa_begin mfa_confirm mood event-page offer-filter offer-page offer_create offer_review order parse_note policy_refresh progress prospect publish publishfee rate recheck refresh_cohort reminder remove reply report report_download report_open retry_event schedule_run send set_duty speak submit subscribe sync task unsubscribe verifyfee voice weights withdraw ask batch-page batch-reset choose-country country crm-page crm-tab csv decline go intervene lead-country match_offer menu mic notice open-draft order-project parse-note personal print proposal pull quick refresh sample_mode taskdone template today week button link select checkbox file radio details form'.split(' '))
 const safe=k=>known.has(k)?k:'other'
 const after=(type,code)=>{
  const t=performance.now(),origin=current
  queue(type,safe(code),performance.now()-t,origin)
 }
 document.addEventListener('click',e=>{
  const b=e.target.closest('button,a,summary,.notify-item')
  if(!b)return
  const key=b.dataset.act||b.form?.dataset.op||({SUMMARY:'details',A:'link'})[b.tagName]||'button'
  after(['csv','print','apply_download','report_download'].includes(key)?'export':'button',key)
 },true)
 document.addEventListener('submit',e=>after('form',e.target.dataset.op||'form'),true)
 document.addEventListener('change',e=>{
  const key=e.target.matches('select')?'select':e.target.type
  if(['select','checkbox','radio','file'].includes(key))queue('change',key)
 },true)
 document.addEventListener('invalid',()=>queue('failure','invalid'),true)
 window.addEventListener('error',()=>queue('failure','script'))
 window.addEventListener('unhandledrejection',()=>queue('failure','render'))
 window.addEventListener('pagehide',flush)
 document.addEventListener('visibilitychange',()=>{if(document.hidden)flush()})
 return {bind,page(k,t){current=k;queue('page',k,performance.now()-t)},flush,queue}
})()
