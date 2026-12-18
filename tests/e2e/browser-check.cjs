const {chromium}=require('playwright'),fs=require('fs'),assert=require('assert');
const demo=process.env.MX_DEMO_TEST==='1'
let config=Object.fromEntries(fs.readFileSync(process.env.MX_CONFIG||'.env.trial','utf8').trim().split(/\r?\n/).map(s=>s.split('=')))
async function run(){
 let browser=await chromium.launch({channel:'msedge',headless:true,downloadsPath:require('node:os').tmpdir()})
 try {
 for(const [role,pages] of Object.entries({staff:['assess','daily','chat','inbox','leads','team','orders','help','events','catalog'],student:['assess','help','study','orders','events','chat'],manager:['reports','leads'],admin:['admin'],care:['help','study'],finance:['orders']})){
  let page=await browser.newPage({viewport:{width:1320,height:900}});page.setDefaultTimeout(9000)
  let errors=[];page.on('pageerror',e=>errors.push(e.message))
  page.on('response',x=>{if(x.status()>=400)errors.push(x.status()+' '+new URL(x.url()).pathname)})
  await page.goto(demo?'http://127.0.0.1:18780/':'http://127.0.0.1:18779/')
  await page.locator('footer span').filter({hasText:demo?'本机服务':'临时测试库'}).waitFor();await page.locator('[data-act=login]').click()
  {
  await page.locator('[name=name]').fill(role)
  await page.locator('[name=password]').fill(config['MX_'+role.toUpperCase()+'_PASS'])
  await page.locator('dialog form .primary').click()
  }
  await page.locator('[data-act=logout]').waitFor()
  await page.waitForTimeout(350)
  if(await page.locator('dialog[open]').count())await page.locator('dialog .close').click()
  for(let name of pages){
   await page.locator('nav [data-id="'+name+'"]').click()
   await page.waitForURL('**/#'+name)
   await page.locator('main h1').first().waitFor()
   if(demo&&role==='staff'&&name==='chat'){
    const form=page.locator('form[data-op=chat]')
    for(const name of ['小林','小陈']){
     await form.locator('textarea').fill('新增客户 '+name+'，来自开放日，意向德国')
     await form.locator('button.primary').click()
     await page.locator('body:not(.busy) #log [data-act=open-draft]').nth(name==='小林'?0:1).waitFor()
    }
    await page.locator('#log [data-act=open-draft]').first().click()
    await page.waitForFunction(()=>document.querySelector('dialog [name=alias]')?.value==='小林')
    await page.locator('dialog .close').click()
    console.log('Independent customer drafts passed')
   }
   if(demo&&role==='staff'&&name==='daily'){
    const daily=page.locator('form[data-op=daily]')
    await daily.locator('textarea').fill('拜访学校，完成面谈。明天提交报告。')
    await daily.locator('[data-act=parse-note]').click()
    await page.waitForFunction(()=>document.querySelector('form[data-op=daily] textarea').value.includes('计划'))
    console.log('Structured draft passed')
   }
   if(demo&&role==='student'&&name==='chat'){
    await page.setViewportSize({width:390,height:844})
    await page.locator('[data-act=quick][data-id="有哪些活动"]').click()
    await page.locator('#log [data-act=book]').first().click()
    await page.locator('#log').getByText('已报名，可在活动页查看或取消。',{exact:false}).first().waitFor()
    console.log('Mobile inline booking passed')
   }
   if(demo&&role==='staff'&&name==='catalog'){
    await page.locator('[data-act=country][data-id="日本"]').click()
    assert.equal(await page.locator('.program').count(),1)
    await page.locator('[data-act=choose-country]').click()
    await page.waitForFunction(()=>document.querySelector('[name=destination]')?.value==='日本')
    console.log('Country filter and prefill passed')
   }
   if(demo&&role==='staff'&&name==='leads'){
    await page.locator('[data-act=lead-country][data-id="英国"]').click()
    await page.locator('h2').filter({hasText:'跟进记录 · 50'}).waitFor()
    console.log('Country-specific CRM passed')
   }
   if(role==='staff'&&name==='assess'){
    console.log('starting staff file uploads')
    let form=page.locator('form[data-op=intake]')
    await form.locator('input[type=file]').setInputFiles({name:'sheet.csv',mimeType:'text/csv',buffer:Buffer.from('年龄,学历,方向\n21,高中毕业,电气控制\n17,中职在读,航空')})
    await form.locator('[type=checkbox]').check()
    let result=page.waitForResponse('**/api/intake')
    await form.locator('button.primary').click();assert.equal((await (await result).json()).items.length,2)
    await page.getByText('csv · 第 3 行',{exact:false}).first().waitFor()
    await page.locator('body:not(.busy) .comparison').first().waitFor()
    form=page.locator('form[data-op=intake]')
    await form.locator('input[type=file]').setInputFiles({name:'large.csv',mimeType:'text/csv',buffer:Buffer.from('年龄,学历,方向\n'+'21,高中毕业,电气控制\n'.repeat(500))})
    await form.locator('[type=checkbox]').check()
    const bulk=page.waitForResponse('**/api/intake')
    await form.locator('button.primary').click()
    const outcome=await (await bulk).json()
    assert.equal(outcome.count,500);assert.equal(outcome.items.length,20)
    await page.locator('body:not(.busy) .comparison').nth(9).waitFor()
    console.log('checking all 50 pages')
    for(let i=2;i<=50;i++){
     await page.locator('[data-act=batch-page][data-id="'+i+'"]').first().click()
     await page.locator('body:not(.busy) .comparison').filter({hasText:'csv · 第 '+(i*10+1)+' 行'}).first().waitFor()
    }
    assert.equal(await page.locator('[data-act=batch-page][data-id="51"]').count(),0)
    await page.locator('[data-act=batch-page][data-id="49"]').first().click()
    await page.locator('body:not(.busy) .comparison').filter({hasText:'csv · 第 491 行'}).waitFor()
    await page.evaluate(()=>window.scrollTo(0,0))
   }
   if(role==='manager'&&name==='reports'){
    let res=page.waitForResponse('**/api/report')
    await page.locator('[data-act=week]').click();assert((await res).ok())
    await page.locator('body:not(.busy) table').first().waitFor()
    let dl=page.waitForEvent('download')
    await page.locator('[data-act=csv]').click()
    const d=await dl;assert((await d.suggestedFilename()).endsWith('.csv'));assert.equal(await d.failure(),null)
    for(const kind of ['客户经营分析','员工日报','员工周报','学生关怀周报','投诉处理周报']){
     const response=page.waitForResponse('**/api/report')
     await page.locator('button[data-act=template][data-id="'+kind+'"]').click()
     assert.equal((await (await response).json()).kind,kind)
     await page.locator('body:not(.busy) section h2').filter({hasText:kind+' · '}).first().waitFor()
     if(kind==='客户经营分析'){
      await page.locator('.sales-kpis').waitFor()
      await page.locator('.echart-chart canvas').first().waitFor()
      const kinds=await page.locator('.echart-chart').evaluateAll(els=>els.map(el=>JSON.parse(el.dataset.chart).series[0].type))
      assert(new Set(kinds).size>=2)
      const initial=page.viewportSize()
      for(const width of [320,360,390,430,768,940,1024,1101,1280,1440]){
       await page.setViewportSize({width,height:875})
       assert(await page.evaluate(()=>[...document.querySelectorAll('html,.sales-kpis,.measure,.conversion')].every(el=>el.scrollWidth<=el.clientWidth+1)),'report overflow '+width)
      }
      await page.setViewportSize(initial)
     }else assert.equal(await page.locator('.sales-kpis').count(),0)
     const event=page.waitForEvent('download')
     await page.locator('[data-act=csv]').click()
     const file=await event;assert(file.suggestedFilename().startsWith(kind+'-'))
     const text=fs.readFileSync(await file.path(),'utf8')
     assert(text.includes(kind+' · '))
     if(kind!=='客户经营分析')assert(!text.includes('签约率'))
    }
   }
   if(demo && role==='admin' && name==='admin'){
    await page.locator('[data-act=admin-tab][data-id=knowledge]').click()
    await page.locator('[data-act=knowledge_import]').click()
    const modal=page.locator('dialog[open]')
    await modal.locator('[name=title]').fill('冬令营行前准备')
    await modal.locator('[name=file]').setInputFiles({name:'camp.txt',mimeType:'text/plain',buffer:Buffer.from('冬令营行前准备需要核对集合地点。')})
    const upload=page.waitForResponse('**/api/knowledge_import')
    await modal.locator('button.primary').click()
    assert.equal((await (await upload).json()).added,1)
    const article=page.locator('article').filter({hasText:'冬令营行前准备'}).first()
    await article.locator('[data-act=publish]').click()
    await modal.locator('button.primary').click()
    await article.getByText('已发布',{exact:true}).waitFor()
    await page.locator('[data-act=knowledge_search]').click()
    await modal.locator('[name=text]').fill('冬令营行前准备')
    await modal.locator('button.primary').click()
    await modal.getByText('冬令营行前准备需要核对集合地点。',{exact:true}).waitFor()
    await modal.locator('.close').click()
    console.log('Draft import, publish, retrieval passed')
   }
   if(demo && role==='manager' && name==='reports'){
    await page.locator('form[data-op=subscribe] select').selectOption({label:'员工日报'})
    await page.locator('form[data-op=subscribe] .primary').click()
    await page.locator('[data-act=schedule_run]').first().click()
    await page.locator('body:not(.busy) .archive summary').click()
    await page.locator('[data-act=report_open]').first().click()
    await page.locator('body:not(.busy) section h2').filter({hasText:'员工日报 · '}).first().waitFor()
    console.log('Subscription, generation and history passed')
   }
   for(let width of [390,1320]){
    await page.setViewportSize({width,height:844})
    if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))errors.push('overflow '+name+' @'+width)
   }
  }
  if(errors.length)throw new Error(role+' '+errors.join('|'))
  console.log(role,pages.length,'routes passed');await page.close()
 }
 }finally{await browser.close()}
}
run().catch(e=>{console.error(String(e).replace(/(password|pass|token)\S*/gi,'[hidden]').split('\n').slice(0,6).join('\n'));process.exitCode=1})
