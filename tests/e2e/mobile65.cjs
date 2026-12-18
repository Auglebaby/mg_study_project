const {chromium}=require('playwright'),assert=require('node:assert/strict')
const config=Object.fromEntries(require('fs').readFileSync(process.env.MX_CONFIG,'utf8').trim().split(/\r?\n/).map(s=>s.split('=')))
const base='http://127.0.0.1:18780/'
async function main(){
 const browser=await chromium.launch({channel:'msedge',headless:true})
 const widths=[320,390,768,1366],errors=[],seen=new Set()
 let routes=0,dialogs=0
 try{
 for(const role of ['guest','student','parent','school','care','staff','finance','manager','admin']){
  const page=await browser.newPage({isMobile:true,hasTouch:true,viewport:{width:390,height:844}})
  page.setDefaultTimeout(7000)
  page.on('pageerror',e=>errors.push(role+' '+e.message))
  page.on('response',r=>{if(r.url().endsWith('/api/ui_events')&&!r.ok())errors.push(role+' audit '+r.status())})
  await page.goto(base)
  await page.locator('footer span').filter({hasText:'本机服务'}).waitFor()
  if(role==='guest'){
   assert.equal(await page.locator('.campus-facts dd').count(),3)
   assert.equal(await page.locator('.sales-kpis').count(),0)
   await page.emulateMedia({reducedMotion:'reduce'})
   for(const selector of ['.flight','.plane','.hero h1 path']){
    assert.equal(await page.locator(selector).evaluate(n=>getComputedStyle(n).animationName),'none')
   }
   await page.emulateMedia({reducedMotion:'no-preference'})
   assert.equal(await page.locator('.flight').evaluate(n=>getComputedStyle(n).animationName),'sketch')
  }
  if(role!=='guest'){
   await page.locator('[data-act=login]').first().tap()
   await page.locator('dialog [name=name]').fill(role)
   await page.locator('dialog [name=password]').fill(config['MX_'+role.toUpperCase()+'_PASS'])
   await page.locator('dialog form .primary').tap()
   await page.locator('[data-act=logout]').waitFor()
  }
  const keys=await page.locator('nav button').evaluateAll(nodes=>nodes.map(b=>b.dataset.id))
  if(role==='care')assert.deepEqual(keys.sort(),['applications','chat','help','inbox','study'])
  else assert(keys.length>=6)
  if(role==='admin'){
   assert.equal(await page.locator('.access .bell').count(),0)
   assert(await page.locator('[data-act=logout]').isVisible())
  }
  for(const key of keys){
   if(await page.locator('dialog[open]').count())await page.locator('dialog .close').tap()
   await page.setViewportSize({width:320,height:720})
   await page.locator('.menu').tap()
   await page.locator('nav.open [data-id="'+key+'"]').tap()
   await page.waitForURL('**/#'+key)
   await page.waitForFunction(()=>!document.querySelector('main').innerText.includes('正在读取'))
   assert(!await page.locator('main').getByText('暂时无法读取',{exact:false}).count(),role+' '+key)
   for(const width of widths){
    await page.setViewportSize({width,height:844})
    const bad=await page.evaluate(()=>{
      const root=document.documentElement
      const fields=[...document.querySelectorAll('main input,main select,main textarea,main button,header .access button')].filter(el=>el.offsetWidth&&!el.closest('.table')&&(el.getBoundingClientRect().right>innerWidth+1||el.getBoundingClientRect().x<-1))
      return root.scrollWidth>innerWidth+1||fields.length?[root.scrollWidth,fields.slice(0,2).map(x=>x.name||x.dataset.act)]:null
    })
    if(bad)errors.push(role+' '+key+' '+width+' '+JSON.stringify(bad))
   }
   seen.add(key);routes++
   await page.setViewportSize({width:320,height:720})
   const forms={offers:'offer_create',security:'access_request',cohort:'channel_spend',evaluation:'case_add',ops:'set_duty',orders:'order',events:'activity',leads:'prospect'}
   if(forms[key]&&await page.locator('main [data-act="'+forms[key]+'"]').count()){
     await page.locator('main [data-act="'+forms[key]+'"]').first().tap()
     await page.locator('dialog[open] form').waitFor()
     if(await page.locator('dialog').evaluate(x=>x.scrollWidth>x.clientWidth+1))errors.push(role+' dialog '+key)
     await page.locator('dialog .close').tap();dialogs++
   }
   if(role==='student'&&key==='chat'){
    const input=page.locator('form[data-op=chat] textarea')
    await input.fill('你好')
    await page.locator('form[data-op=chat] .primary').tap()
    await page.locator('body:not(.busy) .care65 [data-act=checkin_preview]').waitFor({state:'attached'})
    await page.locator('.care65 summary').tap()
    await page.locator('[data-act=checkin_preview]').tap()
    await page.locator('body:not(.busy) .care65').getByText(/最近学习和生活/).waitFor()
    await page.locator('.care65 summary').tap()
    assert.equal(await page.locator('[data-act=checkin_preview]').count(),0)
    await page.locator('[data-act=checkin_toggle]').tap()
    await page.locator('body:not(.busy) .care65 summary').filter({hasText:'已关闭'}).waitFor()
    await page.locator('.care65 summary').tap()
    await page.locator('[data-act=checkin_toggle]').tap()
    await page.locator('body:not(.busy) .care65 summary').filter({hasText:'已开启'}).waitFor()
    console.log('PASS mobile check-in, once per cycle, opt out/in')
   }
   if(role==='staff'&&key==='leads'){
    await page.locator('main article').nth(9).waitFor()
    await page.locator('main .feed-pager').first().scrollIntoViewIfNeeded()
    await page.locator('main article').nth(10).waitFor()
    assert.equal(await page.locator('[data-act=crm-page]').count(),0)
    await page.locator('[data-act=crm-tab][data-id=follow]').tap()
    await page.locator('h2').filter({hasText:'跟进明细'}).waitFor()
   }
  }
  if(role==='guest'){
   await page.route('**/api/offers',route=>route.fulfill({status:503,contentType:'application/json',body:'{"detail":"暂不可用"}'}),{times:1})
   await page.locator('.menu').tap();await page.locator('nav.open [data-id=offers]').tap()
   await page.locator('main [data-act=refresh]').waitFor()
   await page.locator('main [data-act=refresh]').tap()
   await page.locator('main h1').waitFor()
  }
  console.log('mobile',role,keys.length,keys.join(','))
  await page.close()
 }
 console.log('matrix',seen.size,'pages',routes,'role/routes',widths.join('/'),routes*widths.length,'checks',dialogs,'forms')
 assert.equal(errors.length,0,errors.slice(0,20).join('|'))
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e.stack.slice(0,1500));process.exitCode=1})
