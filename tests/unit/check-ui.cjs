const fs=require('fs'),assert=require('node:assert/strict'),vm=require('node:vm')
const js=fs.readFileSync(__dirname+'/../../web/app.js','utf8')
const bag={}
vm.runInNewContext([js.match(/function csvCell[\s\S]*?\n}/)[0],fs.readFileSync(__dirname+'/../../web/visit.js','utf8')].join('\n'),bag)
const {csvCell,visitStep}=bag
const shouldInvite=(n,seen,declined,has)=>visitStep({n:typeof n==='number'?n-1:n,at:1,seen,declined,has},1800002,'visit').invite
for(let c of ['=A1','  +2','\t-8','@call','\r\n=1'])assert.ok(csvCell(c).startsWith('"\''))
assert.equal(csvCell('一,"二"\n三'),'"一,""二""\n三"')
assert.equal(csvCell(-5.5),'-5.5')
assert.equal(csvCell(null),'""')
assert.ok(shouldInvite(2,false,false,false))
for(const input of [[1,false,false,false],[3,false,false,false],[2,true,false,false],[2,false,true,false],[2,false,false,true],['2',false,false,false]])assert.equal(shouldInvite(...input),false)
console.log('15 assertions OK')
