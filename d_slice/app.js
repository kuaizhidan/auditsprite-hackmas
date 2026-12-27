"use strict";
const Q=id=>document.getElementById(id);
const yuan=n=>n==null?"—":"¥"+(n/100).toFixed(n%100?2:0);
let state=null,writable=false,busy=false,selected=null;
const descriptions={created:"固定合成批次登记",dispatch:"人为注入错误回执",review:"确定性规则复核",revise:"追加修订回执"};
const nextNames={dispatch:"1 · 注入错误回执",review:"2 · 复核原始凭据",revise:"3 · 生成修订回执"};
function el(tag,val,cls){const n=document.createElement(tag);if(val!=null)n.textContent=val;if(cls)n.className=cls;return n;}
function empty(n){while(n.firstChild)n.removeChild(n.firstChild)}
function addButton(parent,label,meta,cls,fn){const b=el("button",null,cls);b.type="button";b.appendChild(el("strong",label));if(meta)b.appendChild(el("span",meta,"meta"));b.addEventListener("click",fn);parent.appendChild(b);return b;}
function ev(kind){return state.events.find(e=>e.kind===kind);}
function detail(kind,id){
 selected={kind,id};const holder=Q("detail");empty(holder);holder.className="detail";
 const top=el("div",null,"detail-top");holder.appendChild(top);
 if(kind==="row"){
  const row=state.rows.find(r=>r.row_id===id);if(!row)return;
  top.appendChild(el("strong","原始凭据 "+row.row_id));holder.appendChild(el("p","票号 "+row.receipt_id+" · "+yuan(row.amount_cents)+" · "+row.source));
  const re=ev("review");if(re){const hit=re.payload.rule.duplicates.find(x=>x.duplicate_row===id);if(hit){holder.appendChild(el("p","重复依据：票号与金额相同，保留 "+hit.kept_row+"，本行不计入修订总额。"));addButton(top,"查看保留行 "+hit.kept_row,"","secondary",()=>detail("row",hit.kept_row));}}
  holder.appendChild(el("pre",JSON.stringify(row,null,2)));return;
 }
 const e=state.events.find(x=>x.seq===id);if(!e)return;
 top.appendChild(el("strong","事件 #"+e.seq+" · "+descriptions[e.kind]));
 if(e.kind==="review"){
  holder.appendChild(el("p","提交 "+yuan(e.payload.claimed_total_cents)+"，独立规则金额 "+yuan(e.payload.rule.total_cents)+"。复核结果："+e.payload.verdict+"。"));
  e.payload.rule.duplicates.forEach(x=>{const b=el("button","查看重复行 "+x.duplicate_row);b.addEventListener("click",()=>detail("row",x.duplicate_row));top.appendChild(b);});
 }
 if(e.kind==="revise"){
  holder.appendChild(el("p","修订金额 "+yuan(e.payload.corrected_total_cents)+"；原错误仍保留。连接器未验，整体保持 HOLD。"));
  const old=ev("dispatch");if(old){const b=el("button","查看原错误回执");b.addEventListener("click",()=>detail("event",old.seq));top.appendChild(b);}
 }
 holder.appendChild(el("p",e.at,"tiny"));holder.appendChild(el("pre",JSON.stringify(e.payload,null,2)));
}
function render(){
 const d=ev("dispatch"),r=ev("review"),v=ev("revise");
 Q("headline").textContent=v?"修订已核对 · 原错误仍可追溯":r?"退回：重复 B 导致金额错误":d?"已注入反例 · 等待规则复核":"用三张合成小票，审查一次错误结果";
 Q("subline").textContent=v?"本地规则核对已完成。缺真实 Sprite connector，整体不通过。":r?"点击重复行，核对票号、金额与保留行。":d?"这是一条明确的人为反例，不是真实模型错误。":"固定 A=¥42、B=¥68，第二张 B 是重复来源。";
 Q("badge").textContent="HOLD · 连接器未验";
 Q("submitted").textContent=yuan(d&&d.payload.claimed_total_cents);
 Q("checked").textContent=yuan(v?v.payload.corrected_total_cents:r?r.payload.rule.total_cents:null);
 Q("difference").textContent=yuan(r&&r.payload.difference_cents);
 const next=state.next_action;
 Q("action").textContent=next?nextNames[next]:"本地链已完成";
 Q("action").disabled=busy||!writable||!state.current_run||!next;
 Q("reset").disabled=busy||!writable||!state.current_run;
 Q("back").hidden=state.current_run;
 const tasks=Q("tasks");empty(tasks);state.tasks.forEach(t=>{
  const b=addButton(tasks,t.id+" · "+t.title,t.state,"task "+(t.state==="退回"?"returned":""),()=>t.evidence_seq?detail("event",t.evidence_seq):null);b.disabled=!t.evidence_seq;
 });
 const rows=Q("rows");empty(rows);
 state.rows.forEach(x=>{
  const dup=r&&r.payload.rule.duplicates.some(z=>z.duplicate_row===x.row_id);
  const b=el("button",null,"receipt"+(dup?" duplicate":""));b.appendChild(el("span",yuan(x.amount_cents),"amount"));b.appendChild(el("strong",x.row_id+" · 票号 "+x.receipt_id));b.appendChild(el("span",dup?"已证重复，点开查看保留行":x.source,"meta"));b.onclick=()=>detail("row",x.row_id);rows.appendChild(b);
 });
 Q("fixture-hash").textContent="合成输入 SHA-256 "+state.fixture_sha256;
 const events=Q("events");empty(events);state.events.forEach(e=>addButton(events,"#"+e.seq+" · "+descriptions[e.kind],e.at,"event "+(e.kind==="review"?"returned":""),()=>detail("event",e.seq)));
 Q("hold").textContent=state.connector.label+"；本次没有 connector 请求，既不是缓存成功，也不是参赛通过。";
 Q("run-info").textContent="run "+state.run_id+" · "+(state.current_run?"当前运行":"历史只读")+" · "+(writable?"本机私有演示":"只读访问");
 empty(Q("archive"));state.archives.forEach(a=>{const o=el("option",a.created_at+" · "+a.run_id.slice(0,8));o.value=a.run_id;o.selected=a.run_id===state.run_id;Q("archive").appendChild(o)});
 if(selected&&selected.kind==="row"&&state.rows.some(x=>x.row_id===selected.id))detail("row",selected.id);
 else if(selected&&selected.kind==="event"&&state.events.some(x=>x.seq===selected.id))detail("event",selected.id);
 else detail("event",state.events[state.events.length-1].seq);
}
async function get(run){const res=await fetch("/api/state"+(run?"?run="+encodeURIComponent(run):""),{cache:"no-store"});if(!res.ok)throw Error("读取失败");const j=await res.json();state=j.state;writable=j.demo_writable;selected=null;render();}
async function action(name){
 if(busy||!writable||!state.current_run)return;busy=true;render();Q("error").hidden=true;
 try{const res=await fetch("/api/action",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({run_id:state.run_id,action:name})});if(!res.ok)throw Error("操作未确认");const j=await res.json();state=j.state;writable=j.demo_writable;selected=null;Q("action-note").textContent=j.applied?"已保存":j.reason==="ALREADY_RECORDED"?"该操作已经记录，未重复执行":"未执行 · "+j.reason;}
 catch(e){Q("error").hidden=false;Q("error").textContent="操作结果未确认；请刷新核对原事件，不自动重发。";}
 finally{busy=false;render();}
}
function report(e){Q("error").hidden=false;Q("error").textContent=String(e.message||e);}
Q("action").onclick=()=>state&&state.next_action&&action(state.next_action);
Q("reset").onclick=()=>{if(confirm("开始新的固定合成演示？上一轮回执和证据保留。"))action("reset")};
Q("back").onclick=()=>get().catch(report);Q("archive").onchange=()=>get(Q("archive").value).catch(report);
get().catch(report);
