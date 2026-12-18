const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const fs=require('fs')
const path=require('path')
const crypto=require('crypto')
const root='http://127.0.0.1:18783/'
const config=Object.fromEntries(fs.readFileSync(process.env.MX_CONFIG,'utf8').trim().split(/\r?\n/).map(s=>s.split('=')))
assert.equal(process.env.MX_DEMO_TEST,'1')
const name='join_'+crypto.randomBytes(5).toString('hex')
const password='Aa2'+crypto.randomBytes(15).toString('hex')
const pending=()=>Object.keys(localStorage).filter(k=>k.startsWith('mx.audit.2.')).length
async function checkButton(locator){
 const box=await locator.boundingBox()
 assert.ok(box,'missing button')
 const {width,height}=locator.page().viewportSize()
 const name=await locator.getAttribute('data-act')
 assert.ok(box.x>=-1&&box.y>=-1&&box.x+box.width<=width+1&&box.y+box.height<=height+1,name+' bounds '+width+' '+JSON.stringify(box))
 assert.ok(await locator.evaluate(el=>el.getBoundingClientRect().height>=44),name+' too short '+width+' '+JSON.stringify(box)+' '+await locator.evaluate(el=>getComputedStyle(el).minHeight))
 assert.ok(await locator.evaluate(el=>{
  const r=el.getBoundingClientRect()
  return el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))
 }),name+' obscured '+width)
}
async function run(){
 const browser=await chromium.launch({channel:'msedge',headless:true})
 const errors=[]
 const open=async(mobile)=>{
  const page=await browser.newPage(mobile?{viewport:{width:360,height:760},isMobile:true,hasTouch:true,userAgent:'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Mobile MicroMessenger/8.0'}:{viewport:{width:1366,height:900}})
  page.setDefaultTimeout(13000)
  page.on('pageerror',e=>errors.push(e.message))
  await page.goto(root+(mobile?'#wechat':''))
  await page.locator('footer span:last-child').filter({hasText:'本机服务'}).waitFor()
  return page
 }
 const login=async(page,user,pass)=>{
  await page.locator('header [data-act=login]').click()
  await page.locator('dialog [name=name]').fill(user)
  await page.locator('dialog [name=password]').fill(pass)
  await page.locator('dialog form .primary').click()
  await page.locator('header [data-act=logout]').waitFor()
 }
 try{
  const call=async(page,op,body=null,expected=200)=>{
   const [status,result]=await page.evaluate(async ([op,body])=>{
    const r=await fetch('/api/'+op,body?{method:'POST',headers:{'X-MX':'1','Content-Type':'application/json'},body:JSON.stringify(body)}:{})
    return [r.status,await r.json()]
   },[op,body])
   assert.equal(status,expected,op+' status '+status+' expected '+expected)
   return result
  }
  const guest=await open(false)
  assert.equal(await guest.locator('[data-act=profile]').count(),0)
  await call(guest,'profile',null,403)
  await call(guest,'avatar_save',{version:'invalid',base64:'bad'},403)
  await call(guest,'avatar_remove',{version:'invalid'},403)
  await call(guest,'profile_save',{title:'访客'},403)
  await call(guest,'sms_send',{purpose:'profile',phone:'13800000008'},403)
  // Use the API page for the second device. A UI tab polls every 12 s and can
  // consume the first 401 before the assertion, then reload as a guest (403).
  const student=await open(true),second=await browser.newPage()
  await second.goto(root+'api/base')
  await call(second,'login',{name:'student',password:config.MX_STUDENT_PASS})
  assert.equal((await call(second,'profile')).account,'student')
  let phoneTest,phoneCode
  for(const role of ['admin','student','care','parent','school','finance','staff','manager']){
   const current=config['MX_'+role.toUpperCase()+'_PASS']
   const page=role==='student'?student:await open(role==='care')
   await login(page,role,current)
   const self=await call(page,'profile')
   assert.equal(self.account,role)
   assert.deepEqual(Object.keys(self).sort(),['account','avatar','email','mfa','phone','role','teacher','team','title','version'])
   const dialog=page.locator('dialog[open]')
   const act=key=>page.locator('[data-act="'+key+'"]:visible').first()
   const field=name=>dialog.locator('[name="'+name+'"]')
   const send=()=>dialog.locator('form .primary').click()
   const access=key=>page.locator('header [data-act="'+key+'"]')
   for(const width of [320,390,768,1100,1101,1366]){
    await page.setViewportSize({width,height:720})
    await checkButton(access('profile'))
    await checkButton(access('logout'))
    assert.equal(await access('profile').locator('strong').innerText(),'个人中心')
    if(role==='admin'&&width>1100)await checkButton(access('profile-password'))
    if(process.env.MX_SHOTS&&((role==='admin'&&[390,1366].includes(width))||(role==='student'&&[390,1101].includes(width))))
     await page.screenshot({path:path.join(process.env.MX_SHOTS,'entry-'+role+'-'+width+'.png')})
   }
   if(role==='admin'){
    await access('profile-password').click()
    await field('current').waitFor()
    await dialog.locator('[data-act=profile]').click()
   }else await act('profile').click()
   await dialog.locator('.self-intro').waitFor()
   for(const width of [320,390,768,1366]){
    await page.setViewportSize({width,height:820})
    assert(await page.evaluate(()=>[document.documentElement,document.querySelector('dialog')].every(el=>el.scrollWidth<=el.clientWidth+1)),role+' overflow '+width)
    for(const key of ['profile','logout']){
     const box=await page.locator('header [data-act='+key+']').boundingBox()
     assert.ok(box&&box.x>=0&&box.x+box.width<=width+1&&box.y+box.height<=820,role+' '+key+' '+width)
    }
   }
   await page.setViewportSize(role==='student'?{width:360,height:760}:{width:1366,height:900})
   if(process.env.MX_SHOTS&&['admin','student'].includes(role))await page.screenshot({path:path.join(process.env.MX_SHOTS,'profile-'+role+'.png')})
   const avatar=dialog.locator('[data-act=profile-avatar]')
   const picker=dialog.locator('[type=file]')
   const face=page.locator('header .self-seal img')
   const picture=async color=>{
    const b64=await page.evaluate(color=>{
     const c=document.createElement('canvas')
     c.width=480;c.height=320
     const ctx=c.getContext('2d')
     ctx.fillStyle=color;ctx.fillRect(0,0,480,320)
     ctx.fillStyle='#f6d89e';ctx.fillRect(120,100,80,100)
     return c.toDataURL().split(',')[1]
    },color)
    return {name:'photo.png',mimeType:'image/png',buffer:Buffer.from(b64,'base64')}
   }
   const savePicture=async color=>{
    await picker.setInputFiles(await picture(color))
    await dialog.locator('canvas').waitFor()
    await field('zoom').press('ArrowRight')
    await field('x').press('ArrowLeft')
    if(process.env.MX_SHOTS&&['admin','student'].includes(role))
     await page.screenshot({path:path.join(process.env.MX_SHOTS,'avatar-'+role+'.png')})
    await act('avatar-save').click()
    await dialog.getByText('头像已更新',{exact:true}).waitFor()
    await page.waitForFunction(()=>document.querySelector('header .self-seal img')?.naturalWidth===256)
    return (await call(page,'profile')).avatar
   }
   assert.equal(self.avatar,'')
   await avatar.click()
   if(role==='admin'){
    await picker.setInputFiles({name:'broken.png',mimeType:'image/png',buffer:Buffer.from('bad')})
    await dialog.getByText('照片无法读取',{exact:false}).waitFor()
    await call(page,'avatar_save',{version:self.version,base64:'bad'},422)
    await call(page,'avatar_save',{version:self.version,account:'student',base64:'bad'},422)
    await call(page,'avatar_remove',{version:self.version},422)
   }
   let token=await savePicture('#144a38')
   const readPhoto=(who,id)=>who.evaluate(async id=>(await fetch('/my-avatar/'+id)).status,id)
   await call(page,'avatar_remove',{version:self.version},409)
   if(role==='admin'){
    assert.equal(await readPhoto(guest,token),403)
    assert.equal(await readPhoto(second,token),404)
    const old=token
    const saved=await call(page,'profile')
    await call(page,'avatar_save',{version:saved.version,base64:'invalid'},422)
    assert.equal((await call(page,'profile')).avatar,old)
    assert.equal(await readPhoto(page,old),200)
    await avatar.click()
    token=await savePicture('#285390')
    assert.notEqual(old,token)
    assert.equal(await readPhoto(page,old),404)
   }
   assert.equal(await readPhoto(page,token),200)
   const viewport=page.viewportSize()
   await dialog.locator('.close').click()
   await page.setViewportSize({width:320,height:650})
   await checkButton(access('profile'))
   await checkButton(access('logout'))
   await face.waitFor()
   await access('profile').click()
   await avatar.waitFor()
   await page.setViewportSize(viewport)
   self.version=(await call(page,'profile')).version
   const title='资料测试'+role
   for(const extra of [{role:'admin'},{teacher:'other'},{account:'parent'},{email:'bad..@example.org'},{team:'其他'},{title:' '}])
    await call(page,'profile_save',{title,version:self.version,...extra},422)
   await act('profile-edit').click()
   await field('title').fill(title)
   await field('email').fill('profile@example.org')
   await send()
   await dialog.locator('.self-note').waitFor()
   const changed=await call(page,'profile')
   assert.equal(changed.title,title)
   assert.equal(changed.email,'p***@example.org')
   await call(page,'profile_save',{title,version:self.version},409)
   const next='Aa9'+crypto.randomBytes(14).toString('hex')
   let version=changed.version
   if(role==='student'){
    await act('profile-phone').click()
    phoneTest='13800000008'
    await field('phone').fill(phoneTest)
    await act('sms-code').click()
    await page.waitForFunction(()=>document.querySelector('dialog [name=code]')?.value.length===6)
    phoneCode=await field('code').inputValue()
    await call(guest,'register',{phone:phoneTest,code:phoneCode,title:'测试',name,password},422)
    const peer=await open(false)
    await login(peer,'parent',config.MX_PARENT_PASS)
    const parent=await call(peer,'profile')
    await call(peer,'phone_change',{version:parent.version,phone:phoneTest,code:phoneCode},422)
    await peer.close()
    await send()
    await dialog.locator('.self-intro').waitFor()
    const bound=await call(page,'profile')
    assert.ok(bound.phone.includes('****')&&!JSON.stringify(bound).includes(phoneTest))
    version=bound.version
    await call(page,'phone_change',{version,phone:phoneTest,code:phoneCode},422)
   }
   const body={current,password:next,confirm:next,version}
   await call(page,'password_change',{...body,current:'wrong'},401)
   await call(page,'password_change',{...body,confirm:'mismatch'},422)
   await call(page,'password_change',{...body,password:current,confirm:current},422)
   await call(page,'password_change',{...body,password:'abcdefgh',confirm:'abcdefgh'},422)
   await dialog.locator('[data-act=profile-password]').click()
   await field('current').fill(current)
   await field('password').fill(next)
   await field('confirm').fill(next)
   await send()
   await dialog.getByText('密码已修改，请重新登录',{exact:true}).waitFor()
   if(role==='student'){
    await call(second,'profile',null,401)
    await call(second,'profile',null,403)
   }
   await call(page,'login',{name:role,password:current},401)
   await field('name').fill(role)
   await field('password').fill(next)
   await send()
   await act('profile').waitFor()
   const fresh=await call(page,'profile')
   assert.equal(fresh.title,title)
   assert.equal(fresh.role,self.role)
   assert.equal(fresh.teacher,self.teacher)
   assert.equal((await call(page,'profile_save',{version:fresh.version,title,email:''})).email,'')
   assert.equal(fresh.avatar,token)
   await face.waitFor()
   await act('profile').click()
   await avatar.click()
   await act('avatar-remove').click()
   await dialog.getByText('确认移除',{exact:true}).click()
   await dialog.getByText('已恢复默认头像',{exact:true}).waitFor()
   assert.equal(await face.count(),0)
   assert.equal(await readPhoto(page,token),404)
   assert.equal((await call(page,'profile')).avatar,'')
   console.log('PASS',role,'avatar, profile, change password, login, 6 widths')
   await page.close()
  }
  assert.deepEqual(errors,[])
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e.message,e.stack?.split('\n').find(x=>x.includes('profile.cjs:')));process.exitCode=1})
