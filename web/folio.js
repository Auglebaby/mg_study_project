// All chart values are derived from the visible report. No separate analytics request.
function splitCounts(total,won,lost){
 if(![total,won,lost].every(x=>Number.isSafeInteger(x)&&x>=0)||won+lost>total)return null
 return [won,total-won-lost,lost]
}

function campusCover(){
 const counts=[['留学目的地',B.countries.length],['课程与项目',B.projects.length],['业务方向',new Set(B.projects.map(p=>p.group).filter(Boolean)).size]]
 const ink='<svg aria-hidden="true" viewBox="0 0 202 23"><path pathLength="1" d="M3 17Q73 -1 199 7Q129 5 62 19" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>'
 const route=`<svg class="skyline" viewBox="0 0 330 124" aria-hidden="true">
  <path class="flight" pathLength="1" d="M4 104C59 119 154 101 148 58C144 24 87 54 129 72C167 88 221 39 287 27" stroke="currentColor" stroke-width="1.6" fill="none"/>
  <path class="plane" d="M279 16L322 19L292 45L291 31L312 22L290 27Z" fill="currentColor"/>
 </svg>`
 return `<div class="hero"><div class="cover-copy">
  <div class="over"><i></i> MEIXUE　/　EDUCATION</div>
  <h1>让<span>世界${ink}</span>成为课堂</h1>
  <p>从一门课，到一段远行。<span>一起找到适合你的学习路径。</span></p>
  ${actions(go('assess','开始升学评估　↗','gold'),go('chat','智能咨询　→','glass'))}
  <dl class="campus-facts">${counts.map(([label,n])=>`<div><dt>${label}</dt><dd>${n}</dd></div>`).join('')}</dl>
 </div>${route}</div>`
}

function salesSummary(curr){
 if(!curr||!['客户经营分析','综合报告'].includes(curr.kind))return ''
 const source=curr.sections[0]||[],now=source.find(r=>r[0]==='本期')
 if(!now)return ''
 const [,total,won,lost,rate]=now
 const parts=splitCounts(total,won,lost)
 if(!parts)return '<p class="muted">统计数量不一致，请核对明细。</p>'
 const prior=source.find(r=>r[0]==='上期')
 const delta=prior&&splitCounts(...prior.slice(1,4))?total-prior[1]:null
 const change=delta===null?'':delta===0?'与上期持平':'比上期'+(delta>0?'增加 ':'减少 ')+Math.abs(delta)+' 条'
 const names=['已签约','跟进中','已流失']
 let cursor=0
 const arcs=parts.map((n,index)=>{
  if(!n)return ''
  const len=n/total*100
  const arc=`<circle class="arc hue-${index}" cx="90" cy="90" r="76" pathLength="100" stroke-dasharray="${len} 100" stroke-dashoffset="-${cursor}"/>`
  cursor+=len
  return arc
 }).join('')
 const ring=`<div class="conversion"><svg viewBox="0 0 180 180" aria-hidden="true" fill="none" stroke-width="12">
  <circle cx="90" cy="90" r="76" stroke="#ffffff26"/><g>${arcs}</g></svg>
  <span>签约率<strong>${total?E(rate):'—'}</strong></span></div>`
 const legend=parts.map((n,i)=>`<li><i class="hue-${i}"></i>${names[i]}<b>${n}</b><span>${total?(n*100/total).toFixed(1)+'%':'—'}</span></li>`).join('')
 return `<div class="sales-kpis">
   <div class="brief"><small>经营概览　 /　 ${E(curr.start)} — ${E(curr.end)}</small>
   <h2>本期新增线索</h2><b>${total}</b> 条<p>${total?change:'本期暂无新增线索'}</p></div>
   ${ring}<ul>${legend}</ul></div>`
}

function bars(title,rows,unit='条'){
 if(!rows.length)return ''
 const max=Math.max(1,...rows.map(r=>r[1]))
 return `<div class="breakdown"><h3>${title}<small>单位 · ${unit}</small></h3>${rows.map(([label,value])=>
  `<div class="measure"><span>${E(label)}</span><svg viewBox="0 0 100 8" preserveAspectRatio="none" aria-hidden="true"><rect width="100" height="8" fill="#e8eee8"/><rect class="fill" width="${value/max*100}" height="8"/></svg><b>${value}</b></div>`).join('')}</div>`
}

function reportChart(curr){
 if(!curr)return ''
 const rows=curr.sections.flatMap(s=>s.slice(1)).filter(r=>Number.isSafeInteger(r[1])&&r[1]>=0)
 const pick=prefix=>rows.filter(r=>r[0].startsWith(prefix+' · ')).map(([label,n])=>[label.slice(prefix.length+3),n])
 const channels=pick('渠道').sort((a,b)=>b[1]-a[1])
 const days=rows.filter(r=>/^\d{4}-\d\d-\d\d 日报$/.test(r[0]))
 const service=rows.filter(r=>/^(签证|申请与签证|其他服务|生活服务|费用问题|教学服务)/.test(r[0]))
 const charts=bars('咨询方向',pick('咨询方向'))+bars('新增线索来源',channels)+bars('签约路径',pick('签约路径'))+
  bars('流失原因',pick('流失记录'))+bars('日报提交',days,'份')+bars('服务分类',service,'件')+bars('办理状态',pick('状态'),'件')
 return charts?`<div class="report-grid">${charts}</div>`:''
}
