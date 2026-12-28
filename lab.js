const $ = id => document.getElementById(id);
const out=$('output'), code=$('code'), scene=$('scene');
let cases, current, version=0, previous;
function node(parent, tag, text) {
  const el=document.createElement(tag);
  if(text!==undefined) el.textContent=text;
  parent.append(el);
  return el;
}
function dirty() {
  version++;
  out.textContent='输入已修改，请重新分析。';
}
function table(parent, headers) {
  const t=node(parent,'table'), tr=node(t,'tr');
  headers.forEach(h=>node(tr,'th',h));
  return t;
}
function grid(id, rows) {
  const box=$(id);
  box.replaceChildren();
  const t=table(box,current.columns.concat(id==='base'?['']:[]));
  for(const row of rows) {
    const tr=node(t,'tr');
    row.forEach((v,i)=>{
      const input=node(node(tr,'td'),'input');
      input.value=v;
      input.setAttribute('aria-label',current.columns[i]);
    });
    if(id==='base') node(node(tr,'td'),'button','删除').onclick=()=>{tr.remove();dirty()};
  }
}
function read(id) {
  return [...$(id).querySelectorAll('tr')].slice(1).map(tr=>{
    const r=[...tr.querySelectorAll('input')].map(e=>e.value);
    const v=r.pop();
    return [...r,/^\d+$/.test(v)?Number(v):null];
  });
}
const rank={A_above_B:'A 领先',B_above_A:'B 领先',tie:'并列'};
function fmt(v) {
  if(Array.isArray(v)) return v.join('/');
  return Object.entries(v).map(([k,[n,d]])=>k+' '+(n/d/100).toFixed(2)).join(' · ');
}
function render(r) {
  out.replaceChildren();
  const show=(tag,text)=>node(out,tag,text);
  const line=(t,...cells)=>{const tr=node(t,'tr');cells.forEach(x=>node(tr,'td',x))};
  if(!r.mode || !['same_on_input','distinguished','already_different'].includes(r.status)){
    show('aside',r.status==='unsupported'?'暂不支持该写法或任务不匹配，请检查列名和聚合操作。':'请检查表格、记录编号与代码。'+(r.error||''));
    return;
  }
  const e=r.evaluation, w=r.window, a=r.adaptive, b=r.decisionBoundary;
  if(w){
    show('h3','最近 '+w.window+' 次 · 最少追加 '+w.minimumRows+' 行');
    show('p','从原表依次追加。编辑区的独立记录仅用于修复复验。');
    const t=table(out,['累计输入','候选','目标']);
    w.prefixes.forEach((p,i)=>line(t,i?w.edits[i-1].join(' + '):'原表',fmt(p.candidate),fmt(p.target)));
  } else {
    show('h3','本次计算'+(e.targetRank?' · 元':' · 通过率'));
    const t=table(out,['输入','候选','目标']);
    line(t,'原表',fmt(e.beforeCandidate),fmt(e.beforeTarget));
    line(t,'追加后',fmt(e.candidateValue),fmt(e.targetValue));
    show('aside',e.rankingReversed?'追加后，两种口径推荐相反的渠道。':e.status==='distinguished'?'追加后结果不同。':'本次追加后数值相同。');
    if(r.evidence){
      const ev=r.evidence;
      show('h3','第 '+ev.start[0]+' 行 · '+ev.candidateUnit+' → '+ev.targetUnit);
      show('pre',ev.expression);
      show('p',ev.explanation);
    } else show('p','识别出的统计口径与目标一致。');
    if(r.counterexample && !a){
      show('h3','自动反例 · 从原表独立追加');
      show('p',e.suggestedRow.join(' / '));
      show('p',fmt(r.counterexample.candidateValue)+' 对比 '+fmt(r.counterexample.targetValue));
    }
    if(b){
      show('h3','决策边界');
      if(b.status==='found'){
        show('p',b.lower.row.slice(1,3).join(' / ')+' 独立复购，最小间隔 '+b.gapFen+' 分。排名使用未舍入值。');
        const t=table(out,['金额（元）','候选','目标']);
        for(const p of [b.lower,b.tie,b.upper].filter(Boolean))
          line(t,(p.row[3]/100).toFixed(2),rank[p.outcome.candidateRank],rank[p.outcome.targetRank]);
      } else show('p','合法复购范围中没有满足目标排名不变的严格反转对。');
    }
    if(a){
      show('h3','最短反例 · 累计追加 '+a.minimumRows+' 行');
      for(const x of [a,a.control].filter(Boolean)){
        show('p',(x===a?'反例':'一分对照')+' · '+(x.edits.map(row=>row.join(' + ')).join('，')||'原表'));
        show('p','候选 '+fmt(x.outcome.candidate)+' / 目标 '+fmt(x.outcome.target));
      }
    }
  }
  if(r.repair){
    const v=r.repair.verification;
    show('h3','修复建议');
    show('pre',r.repair.replacement||'需要人工检查');
    if(r.patched){
      show('p',Object.keys(v.checks).length+' 组样例通过 Pandas 复验。仅修改当前编辑区。');
      const btn=show('button','应用修复并重算');
      btn.className='primary';
      btn.onclick=()=>{previous=code.value;code.value=r.patched;$('undo').hidden=false;run()};
    } else show('p',v?.status==='failed'?'复验发现差异，未应用。':'未完成独立复验，请检查 Pandas 环境或手动核对。');
  }
  const details=show('details');
  node(details,'summary','查看完整分析记录');
  node(details,'pre',JSON.stringify(r,null,2));
}
async function run(){
  const v=++version;
  out.textContent='正在计算与复验…';
  try {
    const res=await fetch('/run',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({name:scene.value,source:code.value,rows:read('base'),edit:read('edit')[0]})});
    const r=await res.json();
    if(v===version)render(r);
  } catch(err){if(v===version)out.textContent='分析失败，请检查本地服务。'}
}
function reset(){
  current=cases[scene.value];
  $('goal').textContent=current.columns.length===4?'目标 · 各渠道买家人均累计消费':'目标 · 曾经及格的学生占比';
  code.value=current.source;
  $('undo').hidden=true;
  grid('base',current.rows); grid('edit',[current.edit]);run();
}
$('editor').oninput=()=>{dirty();$('undo').hidden=true};
$('undo').onclick=()=>{code.value=previous;$('undo').hidden=true;run()};
$('add').onclick=()=>{grid('base',[...read('base'),current.columns.map(()=>'')]);dirty();$('base').scrollTop=$('base').scrollHeight};
$('go').onclick=run;
fetch('/cases').then(res=>res.json()).then(data=>{
  cases=data;scene.onchange=reset;$('reset').onclick=reset;reset();
}).catch(()=>out.textContent='请通过 python -m lab 启动并访问本地地址。');
