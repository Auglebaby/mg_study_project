const rolesCN={student:'学员',care:'辅导老师',parent:'家长',school:'学校客户',staff:'顾问',finance:'财务',manager:'主管',admin:'管理员'}
function entry(mode,account=''){
 const creating=mode==='register'
 const prompt=creating?'填写账号信息。管理员审核并分配身份后，你就可以登录。':'使用你的镁学账号登录，系统将根据身份打开对应的工作台。'
 const password=creating?'new-password':'current-password'
 const identity='<label>账号<input name="name" required autocomplete="username" autocapitalize="none" spellcheck="false" maxlength="28" value="'+E(account)+'" placeholder="'+(creating?'3–28 位小写字母、数字或下划线':'输入账号')+'" '+(creating?'pattern="[a-z][a-z0-9_]{2,27}"':'')+'></label>'
 const info=creating?'<label>称呼<input name="title" required maxlength="30" autocomplete="nickname" placeholder="用于管理员核对身份"></label>'+
  '<label>手机号<input name="phone" required type="tel" inputmode="numeric" autocomplete="tel" maxlength="11" pattern="1[3-9][0-9]{9}" placeholder="用于接收短信验证码"></label>'+
  '<div class="sms-row"><label>短信验证码<input name="code" required inputmode="numeric" maxlength="6" pattern="[0-9]{6}" autocomplete="one-time-code" placeholder="6 位验证码"></label><button type="button" data-act="sms-code" class="minor" style="margin-top:18px">获取验证码</button></div>'+
  '<label>邮箱（可选）<input name="email" type="email" maxlength="100" autocomplete="email" placeholder="name@example.com"></label>':''
 const pwd='<label>密码<input name="password" required type="password" autocomplete="'+password+'" maxlength="100" '+(creating?'minlength="8" pattern="(?=.*[A-Za-z])(?=.*\\d).{8,100}" placeholder="8–100 位，须同时包含字母和数字"':'placeholder="输入密码"')+'></label>'
 const verify=creating?'<label>确认密码<input name="confirm" type="password" required maxlength="100" autocomplete="new-password" placeholder="再输入一次密码"></label>':'<label>动态码 <span class="muted">仅已绑定的账号需要填写</span><input name="otp" autocomplete="one-time-code" inputmode="numeric" pattern="[0-9]{6}" maxlength="6" placeholder="6 位动态码"></label>'
 pop(creating?'注册镁学账号':'欢迎回来','<div class="entry">'+logo+'<p>'+prompt+'</p>'+form(mode,identity+info+pwd+verify,creating?'提交注册申请':'登录')+
  '<div class="entrySwitch">'+(creating?'已有账号？':'首次使用？')+btn(creating?'返回登录':'注册账号',creating?'login':'register','','text')+'</div></div>')
 modal.querySelector('input').focus()
}
function registrationDesk(){
 const pending=list(D.signups,x=>row({title:x.title,detail:x.name+[x.phone?' · '+x.phone:'',x.email?' · '+x.email:''].join(''),state:'待审核'},btn('审核并分配','assign',x.id,'primary')+btn('驳回','reject',x.id)),'当前没有待审核账号')
 const members=list(D.members,x=>row({title:x.title,detail:x.name+(x.teacher?' · 辅导老师 '+x.teacher:''),state:rolesCN[x.role]},btn('调整身份','assign',x.id)),'通过审核的注册账号会显示在这里')
 return '<section class="registration"><div class="over">ACCOUNT REVIEW</div><h2>注册审核 · '+D.signups.length+'</h2><p class="muted">先核对申请人，再分配身份。学员必须关联辅导老师。</p>'+pending+
  '<details><summary>已开通账号 · '+D.members.length+'</summary>'+members+'</details></section>'
}
function assignAccount(id,reject){
 const item=[...D.signups,...D.members].find(x=>x.id===id)
 if(!item)return
 const decision=reject?'驳回':item.state==='启用'?'变更':'批准'
 const meta=hidden65('status',decision)+hidden65('version',item.version)
 const title='<p><strong>'+E(item.title)+'</strong>　'+E(item.name)+'</p>'
 const options=Object.entries(D.roles).map(([k,t])=>'<option value="'+k+'" '+(k===item.role?'selected':'')+'>'+E(t)+'</option>').join('')
 const teachers=D.teachers.filter(x=>x.name!==item.name).map(x=>'<option value="'+E(x.name)+'" '+(x.name===item.teacher?'selected':'')+'>'+E(x.title+' · '+x.name)+'</option>').join('')
 const controls='<label>账号身份<select name="role" required><option value="">请选择身份</option>'+options+'</select></label>'+
  '<label data-mentor>辅导老师<select name="teacher"><option value="">请选择辅导老师</option>'+teachers+'</select></label>'+
  '<label data-team>部门（可选）<input name="team" maxlength="40" value="'+E(item.team||'')+'"></label>'
 pop(reject?'驳回申请':'分配账号身份',title+form('account_review',meta+(reject?'<p>驳回后该账号不能登录。请确认已核对申请人。</p>':controls),reject?'确认驳回':decision==='变更'?'保存并使旧会话失效':'批准并开通',item.id))
 if(reject)return
 const select=modal.querySelector('select[name=role]')
 select.onchange=()=>{
  const teacher=modal.querySelector('[name=teacher]'),team=modal.querySelector('[name=team]')
  teacher.disabled=teacher.closest('label').hidden=select.value!=='student'
  teacher.required=!teacher.disabled
  team.disabled=team.closest('label').hidden=!['care','staff','manager','finance'].includes(select.value)
 }
 select.onchange()
}

// One shared entry for staff workspaces, the main site and WeChat.
function accountIcon(name){
 const paths={
  person:'M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M4 21v-2a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v2',
  lock:'M7 10V7a5 5 0 0 1 10 0v3M6 10h12a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2M12 14v3',
  exit:'M10 4H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h5M9 12h12m-5-5 5 5-5 5',
  next:'m9 6 6 6-6 6',
  edit:'m14 6 4 4M4 20l4.5-1L21 6.5 17.5 3 5 15.5ZM13 20h8',
  phone:'M7 2h10a1 1 0 0 1 1 1v18a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1M11 18h2',
  mail:'M4 5h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2M3 7l9 6 9-6'
 }
 return '<svg class="self-icon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[name]+'"/></svg>'
}
function avatarFace(person,initial){
 const img=person.avatar?'<img alt="" src="/my-avatar/'+E(person.avatar)+'">':''
 return '<span class="self-seal" aria-hidden="true">'+E(Array.from(initial)[0])+img+'</span>'
}
document.addEventListener('error',event=>{
 if(event.target.matches?.('.self-seal img'))event.target.remove()
},true)

function cropSquare(w,h,zoom=1,x=50,y=50){
 const size=Math.min(w,h)/Math.min(3,Math.max(1,zoom))
 return {left:(w-size)*Math.min(100,Math.max(0,x))/100,
         top:(h-size)*Math.min(100,Math.max(0,y))/100,size}
}

function avatarEditor(person){
 const slider=(key,label,min,max,value)=>`<label>${label}<input type="range" name="${key}" min="${min}" max="${max}" value="${value}"></label>`
 pop('个人头像',`<div class="self-panel avatar-editor">
  <div class="avatar-preview">${avatarFace(person,person.title)}<canvas width="320" height="320" hidden aria-label="头像裁剪预览"></canvas></div>
  <input type="file" hidden accept="image/jpeg,image/png,image/webp" aria-label="选择头像图片">
  <p class="muted">支持 JPG、PNG、WebP，最大 10 MB。仅保存裁剪后的方形缩略图。</p>
  <div class="avatar-sliders" hidden>${slider('zoom','缩放',100,300,100)}${slider('x','水平位置',0,100,50)}${slider('y','垂直位置',0,100,50)}</div>
  <p role="status" aria-live="polite"></p>
  <div class="avatar-controls">
   ${btn('选择照片','avatar-pick','','primary')}
   <button type="button" class="primary" data-act="avatar-save" hidden>保存头像</button>
   ${person.avatar?btn('移除头像','avatar-remove','','text'):''}
  </div>
  ${btn('返回个人中心','profile','','text')}
 </div>`)
 modal.scrollTop=0
 const panel=modal.querySelector('.avatar-editor'),find=sel=>panel.querySelector(sel)
 const picker=find('[type=file]'),preview=find('canvas'),ctx=preview.getContext('2d')
 const sliders=find('.avatar-sliders'),note=find('[role=status]'),current=find('.self-seal')
 const select=find('[data-act=avatar-pick]'),save=find('[data-act=avatar-save]'),remove=find('[data-act=avatar-remove]')
 let photo=null,serial=0,submitting=false
 const value=k=>find('[name='+k+']')
 function draw(){
  if(!photo)return
  const w=photo.naturalWidth,h=photo.naturalHeight
  const {left,top,size}=cropSquare(w,h,value('zoom').value/100,+value('x').value,+value('y').value)
  value('x').disabled=w===size
  value('y').disabled=h===size
  ctx.fillStyle='#fffaf1'
  ctx.fillRect(0,0,320,320)
  ctx.drawImage(photo,left,top,size,size,0,0,320,320)
 }
 sliders.oninput=draw
 select.onclick=()=>{picker.value='';picker.click()}
 picker.onchange=async()=>{
  const file=picker.files[0]
  if(!file||submitting)return
  const ticket=++serial
  photo=null
  current.hidden=false
  sliders.hidden=preview.hidden=save.hidden=true
  if(remove){remove.hidden=false;remove.textContent='移除头像'}
  select.className='primary'
  select.textContent='选择照片'
  note.textContent='正在加载照片…'
  try{
   if(!file.size||file.size>10*1024*1024)throw Error('请选择非空且不超过 10 MB 的照片')
   if(!['image/jpeg','image/png','image/webp'].includes(file.type))throw Error('请选择 JPG、PNG 或 WebP 照片')
   const image=new Image()
   await new Promise((resolve,reject)=>{
    const reader=new FileReader()
    image.onload=resolve
    reader.onerror=image.onerror=()=>reject(Error('照片无法读取，请重新选择'))
    reader.onload=()=>{image.src=reader.result}
    reader.readAsDataURL(file)
   })
   if(!panel.isConnected||ticket!==serial||!modal.open)return
   if(image.naturalWidth*image.naturalHeight>50000000)throw Error('照片尺寸过大，请先缩小图片')
   photo=image
   value('zoom').value=100
   value('x').value=value('y').value=50
   draw()
   current.hidden=true
   if(remove)remove.hidden=true
   sliders.hidden=preview.hidden=save.hidden=false
   select.className='minor'
   select.textContent='重新选择'
   note.textContent=''
  }catch(err){if(ticket===serial)note.textContent=err.message}
 }
 async function commit(removing){
  if(submitting||(!removing&&!photo))return
  submitting=true
  ++serial
  note.textContent='正在保存…'
  const controls=[...panel.querySelectorAll('button,input')].filter(el=>!el.disabled)
  controls.forEach(el=>el.disabled=true)
  try{
   const data={version:person.version}
   if(!removing)data.base64=preview.toDataURL('image/jpeg',.93).split(',')[1]
   const updated=await api(removing?'avatar_remove':'avatar_save',data)
   if(updated.account!==B.user){location.reload();return}
   B.avatar=updated.avatar
   header()
   const message=removing?'已恢复默认头像':'头像已更新'
   if(panel.isConnected&&modal.open)profileSummary(updated,message)
   else toast(message)
  }catch(err){note.textContent=err.message}
  finally{controls.forEach(el=>el.disabled=false);submitting=false}
 }
 save.onclick=()=>commit(false)
 if(remove)remove.onclick=()=>{
  if(remove.textContent==='确认移除'){commit(true);return}
  note.textContent='移除后将恢复默认头像。'
  remove.textContent='确认移除'
 }
 select.focus({preventScroll:true})
}

function accountAccess(){
 return `<button type="button" data-act="profile" class="profile-launch" aria-label="个人中心" aria-haspopup="dialog">
  ${avatarFace(B,B.label)}
  <span class="self-caption"><strong>个人中心</strong><small>${E(B.label)}</small></span>
  ${accountIcon('next')}
 </button>
 <button type="button" data-act="profile-password" class="self-pass" aria-haspopup="dialog">${accountIcon('lock')}修改密码</button>
 <button type="button" data-act="logout" class="self-exit" aria-label="退出登录">${accountIcon('exit')}退出</button>`
}

function profileSummary(p,notice=''){
 const item=(icon,name,value,control='')=>'<div class="self-line"><dt>'+accountIcon(icon)+name+'</dt><dd>'+E(value||'未填写')+control+'</dd></div>'
 const phoneAction=btn(p.phone?'更换':'绑定','profile-phone','','text')
 const identity=`<div class="self-intro">
  <button class="avatar-entry" data-act="profile-avatar" type="button">${avatarFace(p,p.title)}<span>${p.avatar?'更换头像':'上传头像'}</span></button>
  <div><b>${E(p.title)}</b><p>${E(p.role)} · ${E(p.account)}</p></div>
  <svg aria-hidden="true" class="self-campus" viewBox="0 0 170 124" fill="none" stroke="currentColor" stroke-linejoin="round">
   <circle cx="116" cy="46" r="31" fill="currentColor" fill-opacity=".13" stroke="none"/>
   <path d="M3 122h166M8 116h155M24 111h132M64 111V46h42v65M61 46h48l-24-29zM85 17V4m-14 42v65m28-65v65M60 73h50M60 77h50M77 111V93a8 8 0 0 1 16 0v18M64 84H18l20-15h26m42 0h27l24 15h-51M21 84v27m130-27v27"/>
   <circle cx="85" cy="59" r="9"/><path d="M85 53v6l4 2m-58 43V93h6v11zm16 0V93h6v11zm70 0V93h6v11zm16 0V93h6v11zM11 51q6-3 10 2 1-6 9-7m2-13q4-2 8 1 2-4 7-4"/>
  </svg>
 </div>`
 const actions=`<div class="self-actions">
  <button type="button" class="primary" data-act="profile-edit">${accountIcon('edit')}编辑个人资料</button>
  <button type="button" class="minor" data-act="profile-password">${accountIcon('lock')}修改密码</button>
 </div>`
 pop('个人中心','<div class="self-panel">'+identity+
  (notice?'<p class="self-note" role="status">'+E(notice)+'</p>':'')+actions+
  '<dl>'+ (p.teacher?item('person','辅导老师',p.teacher):p.team&&p.team!==p.role?item('person','所属部门',p.team):'')+
  item('phone','手机号',p.phone,phoneAction)+item('mail','邮箱',p.email)+'</dl></div>')
 modal.scrollTop=0
}
async function openProfile(action,trigger){
 trigger.disabled=true
 try{
  const p=await api('profile')
  if(!trigger.isConnected||p.account!==B.user){location.reload();return}
  if(action==='profile'){profileSummary(p);return}
  if(action==='profile-avatar'){avatarEditor(p);return}
  const renderForm=(title,op,body,label)=>{
   pop(title,'<div class="self-panel">'+form(op,body,label,'','data-version="'+E(p.version)+'"')+btn('返回个人中心','profile','','text')+'</div>')
   modal.scrollTop=0
  }
  if(action==='profile-edit'){
   renderForm('编辑个人资料','profile_save',
    '<label>显示称呼<input name="title" maxlength="30" required autocomplete="nickname" value="'+E(p.title)+'"></label>'+
    '<label>联系邮箱<input name="email" type="email" autocomplete="off" maxlength="100" placeholder="'+E(p.email?'留空保留 '+p.email:'选填')+'"></label>'+
    (p.email?'<label class="self-clear"><input type="checkbox" name="clearEmail">清除已保存的邮箱</label>':'')+
    '<p class="muted">称呼会显示在业务记录中。邮箱仅保存脱敏信息。</p>','保存资料')
   const box=modal.querySelector('[name=clearEmail]')
   if(box)box.addEventListener('change',()=>{
    const email=box.form.elements.email
    email.disabled=box.checked
    if(box.checked){email.value='';fieldTip(email,'')}
   })
  }else if(action==='profile-phone'){
   renderForm(p.phone?'更换手机号':'绑定手机号','phone_change',
    '<p class="muted">请验证新手机号。保存后仅显示脱敏号码。</p>'+
    '<label>新手机号<input type="tel" name="phone" required inputmode="numeric" maxlength="11" autocomplete="tel" pattern="1[3-9][0-9]{9}" placeholder="11 位手机号"></label>'+
    '<div class="sms-row"><label>短信验证码<input name="code" required inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]{6}" maxlength="6" placeholder="6 位验证码"></label>'+btn('获取验证码','sms-code')+'</div><p class="self-note" role="status" hidden></p>','验证并保存')
  }else{
   const pwd=(name,label)=>'<label>'+label+'<input type="password" required name="'+name+'" maxlength="'+(name==='current'?120:100)+'" autocomplete="'+(name==='current'?'current-password':'new-password')+'"></label>'
   renderForm('修改密码','password_change',
    '<p class="muted">新密码须为 8–100 位，含英文字母和数字。修改后所有设备需重新登录。</p>'+
    pwd('current','当前密码')+pwd('password','新密码')+pwd('confirm','确认新密码')+
    (p.mfa?'<label>验证器动态码<input name="otp" required inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]{6}" maxlength="6" placeholder="请输入最新的 6 位动态码"></label>':''),'确认修改')
  }
 }finally{trigger.disabled=false}
}
function profilePayload(f,d){
 d.version=f.dataset.version
 if(f.dataset.op==='profile_save'){
  if(!d.title.trim())throw Error('请填写显示称呼')
  if(d.clearEmail)d.email=''
  else if(!d.email?.trim())delete d.email
  delete d.clearEmail
 }
 if(f.dataset.op==='password_change'){
  if(d.password!==d.confirm)throw Error('两次新密码输入不一致')
  if(d.current===d.password)throw Error('请使用不同于当前密码的新密码')
 }
}
