const fs=require("node:fs"),vm=require("node:vm")
const code=fs.readFileSync(__dirname+"/../../web/visit.js","utf8")
const tests=[
 ["首次访问", "let x=v(null,1);return !x.invite&&x.state.n===1&&x.state.at===1"],
 ["不足30分", "let x=v(a(),1800000);return !x.invite&&x.state.n===1&&x.state.at===1800000"],
 ["恰好30分","let x=v(a(),1800001);return !x.invite&&x.state.n===1"],
 ["超过30分","let x=v(a(),1800002);return x.invite===true&&x.state.seen===true&&x.state.n===2"],
 ["同次不重弹","let x=v(a(),1800002);let y=v(x.state,1800003);return x.invite&&!y.invite&&y.state.n===2"],
 ["提示过","return !v(a({seen:true}),2000000).invite"],
 ["已拒绝","return !v(a({declined:true}),2000000).invite"],
 ["已留资","return !v(a({has:true}),2000000).invite"],
 ["拒绝事件","let x=v(a(),2000000,'decline');return !x.invite&&x.state.declined===true&&x.state.n===1&&x.state.at===1&&!v(x.state,2100000).invite"],
 ["留资事件","let x=v(a(),2000000,'contact');return !x.invite&&x.state.has===true&&x.state.n===1&&x.state.at===1&&!v(x.state,2100000).invite"],
 ["零时间戳","const x=v(a({at:0}),500);return x.state.n===1&&!x.invite"],
 ["时钟回拨","let x=v(a({at:2000000}),1);return !x.invite&&x.state.at===2000000&&x.state.n===1"],
 ["非对象","return [null,42,'bad',false,[],undefined].every(z=>{let x=v(z,7);return x.invite===false&&x.state.n===1&&x.state.at===7})"],
 ["异常计数","return [-1,0.5,'1',Infinity,NaN,Number.MAX_SAFE_INTEGER+1].every(n=>{let x=v(a({n}),2000000);return !x.invite&&x.state.n===1})"],
 ["损坏记录保留禁止标志","return ['seen','declined','has'].every(k=>{let x=v({n:'坏',at:-8,[k]:true},1);return x.state[k]===true&&!x.invite&&!v(x.state,3000000).invite})"],
 ["缺失时间和第三次","let x=v({n:1},99),y=v(a({n:2}),2000000);return !x.invite&&x.state.n===1&&!y.invite&&y.state.n===3"],
 ["不改输入且确定","let old=Object.freeze(a());let x=v(old,2000000);return x.state!==old&&old.n===1&&JSON.stringify(x)===JSON.stringify(v(old,2000000))"],
 ["压力10万次","let s=null,k=0;for(let i=0;i<100000;i++){let r=v(s,1+i*1800001);s=r.state;k+=Number(r.invite)}return k===1&&s.n===100000&&s.seen===true"]
]
const prep='const a=(x={})=>({n:1,at:1,seen:false,declined:false,has:false,...x}),v=(x,t,k="visit")=>visitStep(x,t,k);'
function run(expr) {
 try { return vm.runInNewContext('"use strict";\n'+code+'\n'+prep+'(()=>{'+expr+'})()',Object.create(null),{timeout:3000,contextCodeGeneration:{strings:false,wasm:false}})===true } catch{return false}
}
const built=run("return typeof visitStep==='function'")
const scores=tests.map(([name,t])=>[name,Number(built&&run(t))])
console.log(JSON.stringify({built,scores,total:scores.reduce((s,x)=>s+x[1],0)}))

if (!scores.every(([,passed])=>passed)) process.exitCode=1
