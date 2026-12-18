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

// Shared by the web and WeChat headers. The server supplies masked contacts only.
function profileSummary(p,notice=''){
 const item=(name,value,control='')=>'<div class="self-line"><dt>'+name+'</dt><dd>'+E(value||'未填写')+'</dd>'+control+'</div>'
 const phoneAction=btn(p.phone?'更换':'绑定','profile-phone','','text')
 const identity='<div class="self-intro"><span aria-hidden="true">'+E(Array.from(p.title)[0])+'</span><div><b>'+E(p.title)+'</b><p>'+E(p.role)+'　·　'+E(p.account)+'</p></div></div>'
 pop('个人中心','<div class="self-panel">'+identity+
  (notice?'<p class="self-note" role="status">'+E(notice)+'</p>':'')+
  '<dl>'+ (p.teacher?item('辅导老师',p.teacher):p.team&&p.team!==p.role?item('所属部门',p.team):'')+
  item('手机号',p.phone,phoneAction)+item('邮箱',p.email)+item('登录密码','••••••••',btn('修改密码','profile-password','','text'))+'</dl>'+
  '<p class="muted">账号与身份由管理员维护。</p>'+btn('编辑个人资料','profile-edit','','primary')+'</div>')
}
async function openProfile(action,trigger){
 trigger.disabled=true
 try{
  const p=await api('profile')
  if(!trigger.isConnected||p.account!==B.user){location.reload();return}
  if(action==='profile'){profileSummary(p);return}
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
