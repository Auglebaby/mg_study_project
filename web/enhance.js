/* Progressive enhancements: Markdown, ECharts reports, lazy folding, validation, media. */
const esc65 = s => String(s ?? '').replace(/[&<>"']/g, a => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[a]));

/* ---------- Markdown (chat answers) ---------- */
function md(text){
  let raw = esc65(text);
  raw = raw.replace(/`([^`]+)`/g, '<code>$1</code>');
  raw = raw.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  raw = raw.replace(/^#{1,4}\s*(.+)$/gm, '<strong class="md-h">$1</strong>');
  raw = raw.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (m, t, u) =>
    '<a class="md-link" href="' + u.replace(/"/g, '%22') + '" target="_blank" rel="noopener noreferrer">' + t + '</a>');
  const lines = raw.split('\n');
  const out = []; let inList = false;
  for (const line of lines){
    const m = line.match(/^\s*[-*]\s+(.+)$/);
    if (m){ if (!inList){ out.push('<ul class="md-list">'); inList = true; } out.push('<li>' + m[1] + '</li>'); }
    else { if (inList){ out.push('</ul>'); inList = false; } if (line.trim()) out.push('<p>' + line + '</p>'); }
  }
  if (inList) out.push('</ul>');
  return out.join('');
}

/* ---------- photos for activities / programs ---------- */
function promoImage(p){
  const c = p && p.country, t = (p && p.title) || '';
  if (c === '德国' || /德国|双元/.test(t)) return 'promo-de.svg';
  if (c === '新加坡' || /新加坡/.test(t)) return 'promo-sg.svg';
  if (c==='英国'||/英国/.test(t))return 'promo-uk.svg';
  if(c==='美国'||/美国/.test(t))return 'promo-us.svg';
  return '';
}
function catalogPromo(action='country'){
  const items = [['promo-de.svg','德国','双元制与工业实践'],['promo-sg.svg','新加坡','国际化升学衔接'],['promo-uk.svg','英国','数字与创新课堂'],['promo-us.svg','美国','探索与实践研学']];
  return '<div class="promo-strip">' + items.filter(x=>B.countries.includes(x[1])).map(([img, name, detail]) =>
    '<button type="button" class="promo-card" data-act="' + action + '" data-id="' + name + '">' +
    '<img src="/assets/' + img + '" alt="' + name + '宣传图" loading="lazy"><span class="promo-cap"><strong>' + name + '</strong><small>' + detail + '</small></span></button>').join('') + '</div>';
}
function eventCard(x, buttons = '', lines = ''){
  const img = 'event-' + (x.image || (/讲座|说明|答疑/.test(x.title)?'lecture':/体验|实践|工作坊/.test(x.title)?'lab':'open')) + '.svg';
  return '<article class="event-card"><img class="event-poster" src="/assets/' + esc65(img) + '" alt="' + esc65((x.title || '活动') + '宣传图') + '" loading="lazy"><div><h3>' + esc65(x.title || x.kind || '活动') + (x.state ? ' <small>' + esc65(x.state) + '</small>' : '') + '</h3><p>' + esc65([x.due, x.time, x.location, x.mode].filter(Boolean).join(' · ')) + '</p><p>' + esc65(x.detail || '') + '</p>' + lines + '</div><div class="actions">' + buttons + '</div></article>';
}

/* ---------- ECharts business reports ---------- */
function reportChart(curr){
  if (!curr || !curr.sections) return '';
  const rows = curr.sections.flatMap(s => s.slice(1)).filter(r => Number.isSafeInteger(r[1]) && r[1] >= 0);
  const pick = prefix => rows.filter(r => String(r[0]).startsWith(prefix + ' · ')).map(([label, n]) => [String(label).slice(prefix.length + 3), n]);
  const channels = pick('渠道').sort((a, b) => b[1] - a[1]);
  const days = rows.filter(r => /^\d{4}-\d\d-\d\d 日报$/.test(r[0])).map(([l, n]) => [String(l).slice(0, 10), n]);
  const service = rows.filter(r => /^(签证|申请与签证|其他服务|生活服务|费用问题|教学服务)/.test(r[0])).map(([l, n]) => [String(l), n]);
  const chart = (title, kind, data, unit = '条') => {
    if (!data || !data.length) return '';
    const opt = buildChart(kind, data, unit);
    return '<div class="echart-card"><h3>' + esc65(title) + '<small>单位 · ' + unit + '</small></h3>' +
      '<div class="echart-chart" data-chart="' + esc65(JSON.stringify(opt)) + '"></div></div>';
  };
  const html = chart('咨询方向', 'pie', pick('咨询方向')) +
    chart('新增线索来源', 'bar', channels) +
    chart('签约路径', 'funnel', pick('签约路径')) +
    chart('流失原因', 'pie', pick('流失记录')) +
    chart('日报提交', 'line', days, '份') +
    chart('服务分类', 'radar', service, '件') +
    chart('办理状态', 'hBar', pick('状态'), '件');
  return html ? '<div class="report-grid echarts-grid">' + html + '</div>' : '';
}
function buildChart(kind, data, unit){
  const palette = ['#1d6b52', '#c8963e', '#4f8f7a', '#3d5a80', '#d07645', '#8a6fa8', '#6f9f4d'];
  const base = {
    color: palette,
    textStyle: { fontFamily: 'Microsoft YaHei, sans-serif', color: '#3f4f47' },
    tooltip: { trigger: kind === 'pie' || kind === 'funnel' ? 'item' : 'axis' },
    grid: { left: 8, right: 16, top: 24, bottom: 8, containLabel: true }
  };
  if (kind === 'pie'){
    return Object.assign(base, { series: [{ type: 'pie', radius: ['42%', '70%'], center: ['50%', '52%'], avoidLabelOverlap: true,
      itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 }, label: { formatter: '{b}\n{c} ' + unit },
      data: data.map(([name, value]) => ({ name, value })) }] });
  }
  if (kind === 'bar'){
    return Object.assign(base, { xAxis: { type: 'category', data: data.map(d => d[0]), axisLabel: { interval: 0, rotate: data.length > 5 ? 32 : 0 } },
      yAxis: { type: 'value', minInterval: 1 }, series: [{ type: 'bar', barMaxWidth: 34, itemStyle: { borderRadius: [6, 6, 0, 0] },
      data: data.map(d => d[1]), label: { show: true, position: 'top' } }] });
  }
  if (kind === 'hBar'){
    return Object.assign(base, { xAxis: { type: 'value', minInterval: 1 }, yAxis: { type: 'category', data: data.map(d => d[0]) },
      series: [{ type: 'bar', barMaxWidth: 22, itemStyle: { borderRadius: [0, 6, 6, 0] }, data: data.map(d => d[1]), label: { show: true, position: 'right' } }] });
  }
  if (kind === 'line'){
    return Object.assign(base, { xAxis: { type: 'category', data: data.map(d => d[0]), boundaryGap: false },
      yAxis: { type: 'value', minInterval: 1 }, series: [{ type: 'line', smooth: true, symbolSize: 7, areaStyle: { opacity: 0.14 },
      data: data.map(d => d[1]), label: { show: true, position: 'top' } }] });
  }
  if (kind === 'funnel'){
    return Object.assign(base, { legend: { bottom: 0 }, series: [{ type: 'funnel', left: '10%', right: '10%', top: 16, bottom: 28,
      minSize: '28%', sort: 'descending', label: { formatter: '{b}: {c}' },
      data: data.map(([name, value]) => ({ name, value })).sort((a, b) => b.value - a.value) }] });
  }
  if (kind === 'radar'){
    const max = Math.max(1, ...data.map(d => d[1]));
    return { color: palette, tooltip: base.tooltip, textStyle: base.textStyle,
      radar: { indicator: data.map(d => ({ name: d[0], max })), splitArea: { areaStyle: { color: ['#f3f7f3', '#fff'] } }, axisName: { color: '#3f4f47' } },
      series: [{ type: 'radar', areaStyle: { opacity: 0.22 }, symbolSize: 6, data: [{ value: data.map(d => d[1]), name: '服务分类' }] }] };
  }
  return base;
}
const chartInstances=new Map()
let chartLoad,chartObserver
function initCharts(){
 for(const [node,entry] of chartInstances){
  if(!node.isConnected){entry.observer?.disconnect();entry.chart.dispose();chartInstances.delete(node)}
 }
 chartObserver?.disconnect()
 const nodes=[...main.querySelectorAll('[data-chart]:not([data-ready])')]
 if(!nodes.length)return
 if(!window.echarts){
  if(chartLoad)return
  chartLoad=document.createElement('script')
  chartLoad.src='/assets/echarts.min.js'
  chartLoad.onload=initCharts
  chartLoad.onerror=()=>{chartLoad=null;for(const node of nodes)node.textContent='图表暂时不可用，可查阅下方数据表。'}
  document.head.append(chartLoad)
  return
 }
 function paint(node){
  if(!node.isConnected||node.dataset.ready||!node.clientWidth)return
  const option=JSON.parse(node.dataset.chart)
  option.animation=!matchMedia('(prefers-reduced-motion: reduce)').matches
  option.tooltip.renderMode='richText'
  option.tooltip.confine=true
  if(node.clientWidth<400&&option.xAxis?.type==='category')option.xAxis.axisLabel={rotate:40,interval:'auto',width:65,overflow:'truncate'}
  const chart=echarts.init(node,null,{renderer:'canvas'})
  chart.setOption(option)
  const observer=window.ResizeObserver?new ResizeObserver(()=>{if(node.isConnected)chart.resize()}):null
  observer?.observe(node)
  node.dataset.ready='1'
  chartInstances.set(node,{chart,observer})
 }
 if(!window.IntersectionObserver){nodes.forEach(paint);return}
 chartObserver=new IntersectionObserver(entries=>entries.forEach(e=>{if(e.isIntersecting)paint(e.target)}),{rootMargin:'250px'})
 nodes.forEach(node=>chartObserver.observe(node))
}
window.addEventListener('resize',()=>{for(const {chart,observer} of chartInstances.values())if(!observer)chart.resize()})
/* ---------- teacher-facing care overview ---------- */
function carePanel65(items){
  const list65 = items || [];
  if (!list65.length) return '';
  const rows = list65.map(x => {
    const status = x.overdue ? '需提醒' : x.sent ? '已提醒' : x.enabled ? '计时中' : '已关闭';
    const meta = [x.days != null ? ('已 ' + x.days + ' 天未联系') : '尚未开始',
      x.last ? ('最近联系 ' + String(x.last).slice(0, 10)) : '',
      x.mood ? ('关怀等级 ' + x.mood) : '', x.score ? ('表达积极度 ' + x.score + '/5') : '', x.moodAt].filter(Boolean).join(' · ');
    return '<article class="care-row"><div><h3>' + esc65(x.title || x.student) + ' <small>' + esc65(status) + '</small></h3><p>' + esc65(meta) + '</p></div></article>';
  }).join('');
  return '<section class="care-panel"><h2>学员关怀 · 7 天未联系</h2><p class="muted">仅展示本人负责的学员；关怀等级与情绪记录仅老师可见，学生端不展示。</p>' + rows + '</section>';
}

/* ---------- inline validation + masking preview ---------- */
function maskPhone(v){ v = String(v || '').replace(/\s+/g, ''); return /^1[3-9]\d{9}$/.test(v) ? v.slice(0, 3) + '****' + v.slice(7) : v; }
function maskEmail(v){ const m = String(v || '').match(/^([^@]+)@(.+)$/); return m ? m[1][0] + '***@' + m[2] : v; }
const PHONE_RE = /^1[3-9]\d{9}$/;
const EMAIL_RE = /^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$/;
function fieldTip(el, message, ok){
  const label = el.closest('label') || el.parentElement; if (!label) return;
  let tip = label.querySelector('.field-tip');
  if (!tip){ tip = document.createElement('small'); tip.className = 'field-tip'; label.append(tip); }
  tip.textContent = message || '';
  tip.classList.toggle('ok', !!ok);
  el.setCustomValidity(ok || !message ? '' : message);
}
function validateField(el){
  if (!el || !el.name || !el.setCustomValidity) return;
  const v = (el.value || '').trim();
  if(el.name==='name'&&el.form?.dataset.op==='register'){fieldTip(el,/^[a-z][a-z0-9_]{2,27}$/.test(el.value)?'':'3–28 位小写字母、数字或下划线，首位为字母',/^[a-z][a-z0-9_]{2,27}$/.test(el.value));return}
  if (el.name === 'phone' || el.type === 'tel'){
    if (!v && !el.required){ fieldTip(el, ''); return; }
    if (!PHONE_RE.test(v)) fieldTip(el, '请输入有效的 11 位手机号', false);
    else fieldTip(el, '脱敏显示：' + maskPhone(v), true);
  } else if (el.name === 'email' || el.type === 'email'){
    if (!v){ fieldTip(el, ''); return; }
    if (!EMAIL_RE.test(v)||v.includes('..')||v.startsWith('.')||v.includes('.@')||/@-|\.-|-\./.test(v)) fieldTip(el, '邮箱格式不正确，例如 name@example.com', false);
    else fieldTip(el, '脱敏显示：' + maskEmail(v), true);
  } else if (el.name === 'code'){
    if (!v || !/^\d{6}$/.test(v)) fieldTip(el, '请输入 6 位短信验证码', false);
    else fieldTip(el, '验证码格式正确', true);
  } else if (el.type === 'password'){
    const form = el.closest('form');
    if (form && (form.dataset.op === 'register'||(form.dataset.op==='password_change'&&el.name!=='current'))){
      if (el.value!==v||!/^(?=.*[A-Za-z])(?=.*\d).{8,100}$/.test(v)) fieldTip(el, '密码须为 8–100 位，且同时包含字母和数字', false);
      else fieldTip(el, '密码强度符合要求', true);
      const confirm = form.querySelector('[name=confirm]');
      if (confirm) validateFieldSingle(confirm);
    }
  }
}
function validateFieldSingle(el){
  const form = el.closest('form'); if (!form) return;
  if (el.name === 'confirm'){
    const pwd = form.querySelector('[name=password]');
    if (pwd && el.value && el.value !== pwd.value) fieldTip(el, '两次密码输入不一致', false);
    else fieldTip(el, el.value ? '两次密码一致' : '', true);
  }
}
document.addEventListener('input', e => { validateField(e.target); }, true);
document.addEventListener('blur', e => { validateField(e.target); validateFieldSingle(e.target); }, true);

/* ---------- SMS code helper (called from app.js click handler) ---------- */
async function sendSms(button){
  const formEl = button.closest('form'); if (!formEl) return;
  const phoneInput = formEl.querySelector('[name=phone]');
  const phone = (phoneInput?.value || '').trim();
  if (!PHONE_RE.test(phone)) { validateField(phoneInput); error(Error('请输入有效的 11 位手机号')); return; }
  button.disabled = true;
  try {
    const res = await api('sms_send', { phone, purpose: formEl.dataset.op==='phone_change'?'profile':'register' });
    if(!formEl.isConnected||phoneInput.value.trim()!==phone){button.disabled=false;return}
    if (res.code){ const code = formEl.querySelector('[name=code]'); if (code){ code.value = res.code; validateField(code); } }
    const note=formEl.querySelector('.self-note')
    if(note){note.hidden=false;note.textContent=res.message||'验证码已发送'}
    else toast(res.message || '验证码已发送');
    let n = 60; button.textContent = n + ' 秒后重发';
    const timer = setInterval(() => { n--; if (n <= 0){ clearInterval(timer); button.disabled = false; button.textContent = '获取验证码'; } else button.textContent = n + ' 秒后重发'; }, 1000);
  } catch (e) { button.disabled = false; throw e; }
}

/* ---------- notice -> business page ---------- */
function noticeTarget(x){
  const t = String((x && (x.topic || '')) + ' ' + (x && (x.title || '')) + ' ' + (x && (x.detail || '')));
  if (/申请材料|院校申请|补件|递交/.test(t))return 'applications';
  if (/custom:|assistant-checkin|打卡/.test(t)) return 'chat';
 if (/账号|注册|待审核|身份|系统管理/.test(t)) return 'admin';
  if (/活动|报名|讲座|开放日/.test(t)) return 'events';
  if (/请假|审批|投诉|反馈|审批/.test(t)) return 'help';
  if (/成绩|考试|学业|进度|截止|材料/.test(t)) return 'study';
  if (/办理|订单|费用|缴费|核验/.test(t)) return 'orders';
  if (/报告/.test(t)) return 'reports';
  if (/线索|客户|跟进/.test(t)) return 'leads';
  if (/评估|研判/.test(t)) return 'assess';
  if (/人工|回复|消息|咨询/.test(t)) return 'chat';
  return 'inbox';
}

function enhanceNow(){initCharts();wireFeeds()}
