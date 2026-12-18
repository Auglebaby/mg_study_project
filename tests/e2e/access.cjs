const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const fs=require('fs')
const path=require('path')
const crypto=require('crypto')
const root='http://127.0.0.1:18785/'
const config=Object.fromEntries(fs.readFileSync(process.env.MX_CONFIG,'utf8').trim().split(/\r?\n/).map(s=>s.split('=')))
assert.equal(process.env.MX_DEMO_TEST,'1')
const name='join_'+crypto.randomBytes(5).toString('hex')
const password='Aa2'+crypto.randomBytes(15).toString('hex')
const pending=()=>Object.keys(localStorage).filter(k=>k.startsWith('mx.audit.2.')).length
async function assertFormRestored(form,values,picture){
 for(const [name,expected] of Object.entries(values)){
  const actual=await form.locator('[name="'+name+'"]').inputValue()
  assert.ok(actual===expected,'lost field: '+name)
 }
 const photo=await form.locator('[name=picture]').evaluate(async el=>{
  const file=el.files[0]
  return file&&[file.size,await base64(file)]
 })
 assert.ok(photo&&photo[0]===Buffer.from(picture,'base64').length&&photo[1]===picture,'lost picture')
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
  const guest=await open(false),admin=await open(false),teacher=await open(false),staff=await open(false)
  for(const [page,role] of [[admin,'admin'],[teacher,'care'],[staff,'staff']]){
   await login(page,role,config['MX_'+role.toUpperCase()+'_PASS'])
   await page.locator('body:not(.busy) header [data-act=logout]').waitFor()
  }
  const call=async(page,op,body=null,expected=200)=>{
   const [status,result]=await page.evaluate(async ([op,body])=>{
    const r=await fetch('/api/'+op,body?{method:'POST',headers:{'X-MX':'1','Content-Type':'application/json'},body:JSON.stringify(body)}:{})
    return [r.status,await r.json()]
   },[op,body])
   assert.equal(status,expected,op+' status '+status+' expected '+expected)
   return result
  }
  assert.equal(await admin.locator('header .bell').count(),0)
  const pos=await admin.locator('header [data-act=logout]').boundingBox()
  assert.ok(pos&&pos.y>0&&pos.y+pos.height<=900)
  assert.equal(await teacher.locator('nav [data-id=reports]').count(),0)
  for(const op of ['reports','leads','admin','orders','logs','ops','daily','team','offers','security','events','evaluation','cohort'])await call(teacher,op,null,403)
  for(const op of ['leave','apply_start','apply_share','apply_revoke','apply_upload','mood','book','order','complaint'])await call(admin,op,{student:'student'},403)
  for(const op of ['base','study','help','applications'])await call(teacher,op)
  console.log('PASS teacher scope, admin personal requests denied, logout visible')
  const draft=await call(staff,'chat',{text:'新增客户 小林，来自开放日，意向德国'})
  assert.equal(draft.page,'prospect')
  assert.equal((await call(teacher,'chat',{text:'查看经营周报'})).page,'inbox')
  const phone='13800000001'
  const task=await call(guest,'sms_send',{phone})
  assert.ok(task.queued&&!task.code)
  const relay=(await call(admin,'admin')).relay
  assert.ok(relay.jobs.length===1&&!JSON.stringify(relay).includes(phone))
  const id=relay.jobs[0].id
  await call(staff,'sms_preview',{id},403)
  await call(admin,'sms_confirm',{id,sent:true},422)
  const preview=await call(admin,'sms_preview',{id})
  assert.ok(preview.qr.startsWith('iVBOR')&&preview.phone===phone)
  const signup={name,password,title:'测试学员',phone,code:preview.body.match(/\d{6}/)[0]}
  await call(guest,'register',signup,422)
  await call(admin,'sms_confirm',{id,sent:true})
  await call(admin,'sms_confirm',{id,sent:true},409)
  await call(guest,'register',signup)
  await call(guest,'register',signup,409)
  console.log('PASS simulated manual QR relay, confirmation and one-time registration')
  const contact='13800000009'
  const profile=(await call(teacher,'profile'))
  const pendingPhone=await call(teacher,'sms_send',{phone:contact,purpose:'profile'})
  assert.ok(pendingPhone.queued&&!pendingPhone.code)
  await admin.locator('nav [data-id=admin]').click()
  await admin.locator('[data-act=admin-tab][data-id=relay]').click()
  const queueItem=admin.locator('article').filter({hasText:'更换手机号'})
  await queueItem.waitFor()
  assert.ok(!(await queueItem.textContent()).includes(contact))
  await queueItem.locator('[data-act=sms_preview]').click()
  const panel=admin.locator('.sms-qr')
  await panel.waitFor()
  assert.ok(await panel.locator('img').evaluate(el=>el.complete&&el.naturalWidth>100))
  const code=(await panel.textContent()).match(/更换手机号验证码 (\d{6})/)[1]
  const bind={version:profile.version,phone:contact,code}
  await call(teacher,'phone_change',bind,422)
  await panel.locator('[data-act=sms_confirm]').click()
  await admin.locator('body:not(.busy) main').filter({hasText:'暂无待发送的验证码'}).waitFor()
  const bound=await call(teacher,'phone_change',bind)
  assert.ok(bound.phone.includes('****')&&!JSON.stringify(bound).includes(contact))
  await call(teacher,'phone_change',{...bind,version:bound.version},422)
  console.log('PASS simulated change-phone queue, QR UI, activation and replay protection')
  await admin.locator('[data-act=shortcut_config]').click()
  const setup=admin.locator('dialog .pair-setup')
  await setup.waitFor()
  const hostChoice=setup.locator('[name=address]')
  assert.equal(await hostChoice.inputValue(),'')
  await hostChoice.selectOption('127.0.0.1')
  for(const width of [320,390,768,1366]){
   await admin.setViewportSize({width,height:900})
   assert.ok(await admin.evaluate(()=>document.querySelector('dialog').scrollWidth<=document.querySelector('dialog').clientWidth+1))
  }
  await setup.locator('[name=peer]').fill('127.0.0.2')
  await setup.locator('[name=phone]').fill('13800000009')
  await setup.locator('[name=current]').fill(config.MX_ADMIN_PASS)
  await setup.locator('[name=consent]').check()
  const starting=admin.waitForResponse('**/api/shortcut_start')
  await setup.locator('.primary').click()
  assert.equal((await starting).status(),200)
  const pairing=admin.locator('dialog .pairing')
  await pairing.waitFor()
  await pairing.locator('.pair-once summary').click()
  assert.ok(await pairing.locator('img').evaluate(el=>el.complete&&el.naturalWidth>100))
  assert.ok(await pairing.locator('.pair-cert').evaluate(el=>el.href.startsWith('data:application/pkix-cert;base64,')))
  await admin.locator('dialog .close').click()
  await admin.locator('body:not(.busy) [data-act=shortcut_stop]').waitFor()
  await admin.waitForFunction(()=>!document.querySelector('.pair-once'))
  admin.once('dialog',d=>d.accept())
  await admin.locator('[data-act=shortcut_stop]').click()
  await admin.locator('body:not(.busy) [data-act=shortcut_config]').waitFor()
  if(process.env.MX_SHOTS)await admin.screenshot({path:path.join(process.env.MX_SHOTS,'relay.png')})
  console.log('PASS isolated pair UI, 4 widths, one-time code cleanup, certificate and shutdown')
  const picture=fs.readFileSync('web/apple-touch-icon.png').toString('base64')
  const fields={school:'测试大学',country:'德国',term:'2030 春',major:'音乐',fees:'课程费：300',backgrounds:'高中',materials:'成绩单',source:'校务公开',currency:'CNY',until:'2030-01-01',picture}
  await call(staff,'offer_create',{...fields,picture:'YmFk'},422)
  const rid=(await call(staff,'offer_create',fields)).id
  {
  // Lose the session after filling all the fields. Only an explicit resubmit may write.
  await staff.locator('nav [data-id=offers]').click()
  await staff.locator('[data-act=offer_create][data-id=""]').click()
  const draft=staff.locator('dialog form[data-op=offer_create]')
  const {picture:photoData,...values}={...fields,school:'断线回归大学'}
  for(const [name,value] of Object.entries(values)){
   const el=draft.locator('[name='+name+']')
   if(name==='country')await el.selectOption(value)
   else await el.fill(value)
  }
  await draft.locator('[name=picture]').setInputFiles('web/apple-touch-icon.png')
  await draft.locator('.poster-preview').waitFor()
  const writes=[]
  staff.on('response',res=>{if(res.url().endsWith('/api/offer_create'))writes.push(res.status())})
  await staff.context().clearCookies()
  await draft.locator('.primary').click()
  const resume=staff.locator('dialog[open] form[data-op=login]')
  await Promise.race([resume.waitFor(),staff.locator('header [data-act=login]').waitFor()])
  assert.ok(await resume.isVisible(),'expired session discarded school form, HTTP '+writes.join(','))
  assert.equal(await resume.locator('[name=name]').inputValue(),'staff')
  assert.ok(await resume.locator('[name=name]').evaluate(el=>el.readOnly))
  await staff.setViewportSize({width:320,height:650})
  await resume.locator('[name=password]').fill('InvalidPassword807')
  await resume.locator('.primary').click()
  await staff.locator('dialog .error').waitFor()
  await resume.locator('[name=password]').fill(config.MX_STAFF_PASS)
  await resume.locator('.primary').click()
  await draft.waitFor()
  await assertFormRestored(draft,values,photoData)
  assert.equal(writes.filter(x=>x===200).length,0)
  const saved=staff.waitForResponse('**/api/offer_create')
  await draft.locator('.primary').click()
  const savedResult=await saved
  assert.equal(savedResult.status(),200)
  await staff.locator('body:not(.busy) dialog:not([open])').waitFor({state:'attached'})
  const records=(await call(staff,'offers')).records.filter(x=>x.school===values.school)
  assert.equal(records.length,1)
  assert.equal(records[0].state,'待复核')
  assert.ok(records[0].photo)
  assert.equal(writes.filter(x=>x===200).length,1)
  console.log('PASS new school after session expiry, one submission with original photo')
  }
  const photo=async (key,expected)=>{
   const img=await guest.request.get(root+'school-image/'+key)
   assert.equal(img.status(),expected)
   if(expected===200)assert.equal(img.headers()['content-type'],'image/jpeg')
  }
  await photo(rid,404)
  await call(admin,'offer_review',{id:rid,status:'上架'})
  await photo(rid,200)
  await admin.locator('nav [data-id=offers]').click()
  await admin.locator('[data-act=offer_create][data-id="'+rid+'"]').click()
  await admin.locator('dialog [name=picture]').setInputFiles('web/apple-touch-icon.png')
  await admin.locator('.poster-preview').waitFor()
  // Session can expire between the account check and the actual POST.
  await admin.route('**/api/offer_create',route=>route.fulfill({status:401,contentType:'application/json',body:JSON.stringify({detail:'会话已过期，请刷新'})}),{times:1})
  await admin.locator('dialog form .primary').click()
  const auth=admin.locator('dialog form[data-op=login]')
  await auth.locator('[name=password]').fill(config.MX_ADMIN_PASS)
  await auth.locator('.primary').click()
  const retained=admin.locator('dialog form[data-op=offer_create]')
  await retained.waitFor()
  await assertFormRestored(retained,{original:rid,school:fields.school},picture)
  const req=admin.waitForResponse('**/api/offer_create')
  await admin.locator('dialog form .primary').click()
  const result=await req
  assert.equal(result.status(),200)
  const next=(await result.json()).id
  await call(admin,'offer_review',{id:next,status:'上架'},403)
  await photo(rid,200);await photo(next,404)
  const manager=await open(false)
  await login(manager,'manager',config.MX_MANAGER_PASS)
  await call(manager,'offer_review',{id:next,status:'上架'})
  await photo(rid,404);await photo(next,200)
  await guest.locator('nav [data-id=offers]').click()
  await guest.locator('img.campus-photo[src="/school-image/'+next+'"]').waitFor()
  await guest.waitForFunction(()=>document.querySelector('img.campus-photo')?.naturalWidth>0)
  await call(admin,'offer_review',{id:next,status:'下架'})
  await photo(next,404)
  console.log('PASS school picture upload, review, replacement, withdrawal')
  await admin.locator('nav [data-id=inbox]').click()
  await admin.locator('body:not(.busy) .inbox-brief').waitFor()
  if(process.env.MX_SHOTS)await admin.screenshot({path:path.join(process.env.MX_SHOTS,'admin.jpg')})
  await admin.locator('header [data-act=logout]').click()
  await admin.locator('dialog[open] form[data-op=logout] .primary').click()
  await admin.locator('header [data-act=login]').waitFor()
  assert.equal((await call(admin,'base')).role,'guest')
  assert.deepEqual(errors,[])
  console.log('PASS logout and browser script checks')
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
