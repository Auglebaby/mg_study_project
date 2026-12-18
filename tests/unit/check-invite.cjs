const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict')
const read = file => fs.readFileSync(__dirname + '/../../web/' + file, 'utf8')
const app = read('app.js')
const source = app.slice(app.indexOf('const visitKey='), app.indexOf('async function render(',app.indexOf('const visitKey=')))
function simulate(record, {time=2000000, employee=false, blocked=false}={}) {
  let count=0
  const context={B:{},emp:()=>employee, Date:{now:()=>time},btn(){},actions(){},
    localStorage:{getItem(){return record},setItem(key,data){
      if(blocked) throw Error('quota')
      assert.equal(key,'mx-visits-visitor')
      record=data
    }},
    pop(){count++}}
  vm.runInNewContext((fs.existsSync(__dirname+'/../../web/visit.js')?read('visit.js'):'')+'\n'+source,context)
  context.invite()
  return {get count(){return count},state:()=>JSON.parse(record),...context}
}
const old=JSON.stringify({n:1,at:0,seen:false,declined:false,has:false})
assert.equal(simulate(old,{time:5}).count,0)
assert.equal(simulate(old,{time:1800000}).count,0)
assert.equal(simulate(JSON.stringify({n:2,at:1999999,seen:false})).count,0)
const second=simulate(old)
assert.equal(second.count,1)
second.invite()
assert.equal(second.count,1)
second.rememberFlag('declined')
second.rememberFlag('has')
assert.ok(second.state().declined && second.state().has && second.state().seen)
assert.equal(simulate(old,{employee:true}).count,0)
assert.equal(simulate(old,{blocked:true}).count,0)
assert.equal(simulate('{').count,0)
assert.equal(simulate('null').count,0)
assert.equal(simulate(JSON.stringify({n:1,at:3000000})).state().at,3000000)
assert.match(read('index.html'),/defer src="\/assets\/visit.js".*defer src="\/assets\/app.js"/s)
const memoryCode=app.match(/function localMem\(\)\{[\s\S]*?\n}/)[0]
for (const [raw,expected] of [['{"title":"课","until":101}','课'],['{"title":"课","until":100}',''],['{','']]) {
  const memory=vm.runInNewContext(memoryCode+'\nlocalMem()', {Date:{now:()=>100},localStorage:{getItem:()=>raw}})
  assert.equal(memory,expected)
}
console.log('Invitation integration OK')
