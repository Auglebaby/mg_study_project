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
  await call(guest,'profile_save',{title:'访客'},403)
  await call(guest,'sms_send',{purpose:'profile',phone:'13800000008'},403)
  const student=await open(true),second=await open(false)
  await login(second,'student',config.MX_STUDENT_PASS)
  let phoneTest,phoneCode
  for(const role of ['student','care','parent','school','finance','staff','manager','admin']){
   const current=config['MX_'+role.toUpperCase()+'_PASS']
   const page=role==='student'?student:await open(role==='care')
   await login(page,role,current)
   const self=await call(page,'profile')
   assert.equal(self.account,role)
   assert.deepEqual(Object.keys(self).sort(),['account','email','mfa','phone','role','teacher','team','title','version'])
   const dialog=page.locator('dialog[open]')
   const act=key=>page.locator('[data-act="'+key+'"]:visible').first()
   const field=name=>dialog.locator('[name="'+name+'"]')
   const send=()=>dialog.locator('form .primary').click()
   await act('profile').click()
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
   await act('profile-password').click()
   await field('current').fill(current)
   await field('password').fill(next)
   await field('confirm').fill(next)
   await send()
   await dialog.getByText('密码已修改，请重新登录',{exact:true}).waitFor()
   if(role==='student')await call(second,'profile',null,401)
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
   console.log('PASS',role,'profile, change password, login, 4 widths')
   await page.close()
  }
  assert.deepEqual(errors,[])
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e.message,e.stack?.split('\n').find(x=>x.includes('profile.cjs:')));process.exitCode=1})
