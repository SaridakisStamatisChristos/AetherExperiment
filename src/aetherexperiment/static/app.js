"use strict";
const $=id=>document.getElementById(id);
const token=document.querySelector('meta[name="aether-token"]').content;
let registry=[],gallery=[],offset=0,chart=null,refreshTask=Promise.resolve(),refreshPending=0,pageTotal=0;
const pretty=x=>JSON.stringify(x,null,2);
function error(e){$("error").textContent=String(e);$("error").style.display="block";setTimeout(()=>$("error").style.display="none",6000)}
async function api(path,body){const headers={"X-Aether-Token":token};const init={headers};if(body!==undefined){init.method="POST";headers["Content-Type"]="application/json";init.body=typeof body==="string"?body:JSON.stringify(body)}const res=await fetch(path,init);const data=await res.json();if(!res.ok)throw Error(data.error||res.status);return data}
function query(path,params){return path+"?"+new URLSearchParams(params)}
function readPlan(){return $("plan").value}
function setPlan(raw){const p=JSON.parse(raw);$("plan").value=raw;$("question").value=p.question;$("method").value=p.design.method;$("size").value=p.design.size||1;$("replicates").value=p.design.replicates||1;$("entropy").value=(raw.match(/"entropy"\s*:\s*(\d+)/)||[])[1]||String(p.entropy);$("family").value=p.analysis_family||"descriptive";$("evaluator").value=p.evaluator}
async function apply(){const edited=await api("/api/form",{plan_json:readPlan(),question:$("question").value,method:$("method").value,size:Number($("size").value),replicates:Number($("replicates").value),entropy:$("entropy").value,analysis_family:$("family").value});setPlan(edited.plan_json)}
function option(select,value,label){const o=document.createElement("option");o.value=value;o.textContent=label;select.append(o)}
function campaign(){if(!$("campaign").value)throw Error("Freeze or select a campaign first");return $("campaign").value}
function refresh(preferred=null){
  refreshPending++;
  const task=refreshTask.catch(()=>{}).then(()=>refreshOnce(preferred));
  refreshTask=task.finally(()=>refreshPending--);
  return refreshTask;
}
async function refreshOnce(preferred){
  const d=await api("/api/campaigns");
  const old=preferred||$("campaign").value;
  $("campaign").replaceChildren();
  for(const id of d.campaigns)option($("campaign"),id,id.slice(0,16));
  if(d.campaigns.includes(old))$("campaign").value=old;
  else if(preferred)throw Error("Frozen campaign not present in the ledger");
  if(preferred)offset=0;
  if(d.error)error(d.error);
  if(!$("campaign").value)return;
  const cid=campaign();
  const status=await api(query("/api/status",{campaign:cid}));
  const params={campaign:cid,offset,limit:25};if($("filter").value)params.state=$("filter").value;
  const page=await api(query("/api/trials",params));
  if($("campaign").value!==cid)return;
  $("executionState").textContent=d.active===cid?d.phase+" · "+status.counts.running+" active / "+d.configured_workers+" configured workers":"idle for selected campaign";
  pageTotal=page.total;
  $("counts").replaceChildren();
  for(const [k,v] of Object.entries({planned:status.planned,...status.counts,attempts:status.attempts})){const el=document.createElement("div");el.className="count";el.textContent=k;const n=document.createElement("strong");n.textContent=v;el.append(n);$("counts").append(el)}
  $("trials").replaceChildren();
  for(const row of page.rows){const tr=document.createElement("tr");for(const v of [row.spec.point,row.spec.replicate,JSON.stringify(row.spec.parameters),row.state,row.attempt??"—"]){const td=document.createElement("td");td.textContent=v;tr.append(td)}const td=document.createElement("td");if(row.blob){const btn=document.createElement("button");btn.textContent="Inspect";btn.onclick=async()=>{try{$("artifact").textContent=pretty(await api(query("/api/artifact",{campaign:cid,trial:row.id})))}catch(e){error(e)}};td.append(btn)}tr.append(td);$("trials").append(tr)}
  $("pageState").textContent=page.total?(offset+1)+"–"+Math.min(offset+page.rows.length,page.total)+" of "+page.total:"No matching trials";
}
let zoomStart=0,zoomEnd=1,selectedTrial=null;
function draw(data){const svg=$("plot");svg.replaceChildren();const ns="http://www.w3.org/2000/svg";function el(tag,attrs,text){const n=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);if(text)n.textContent=text;svg.append(n);return n}const good=data.points.filter(p=>p.value!==null);const values=good.map(p=>p.value);const lo=values.length?Math.min(...values):0,hi=values.length?Math.max(...values):1;const min=lo===hi?lo-1:lo,max=lo===hi?hi+1:hi;const scale=Math.max(Math.abs(min),Math.abs(max),1);const span=max/scale-min/scale;const xmax=Math.max(1,...data.points.map(p=>p.ordinal));const start=zoomStart*xmax,end=zoomEnd*xmax;el("path",{d:"M48 20 V235 H620",stroke:"#8daec6",fill:"none"});for(const p of data.points){if(p.ordinal<start||p.ordinal>end)continue;const x=48+570*(p.ordinal-start)/Math.max(end-start,1);if(p.value===null){el("text",{x,y:251,fill:"#ff7b82","font-size":15},"×");continue}const y=235-210*(p.value/scale-min/scale)/(span||1);const c=el("circle",{cx:x,cy:y,r:p.id===selectedTrial?6:3.5,fill:"#65dec7",tabindex:0,role:"button","aria-label":"Inspect trial "+p.ordinal});const choose=()=>{selectedTrial=p.id;$("plotSelection").textContent=pretty(p);draw(data);};c.onclick=choose;c.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();choose();}};const title=document.createElementNS(ns,"title");title.textContent=p.id+" : "+p.value;c.append(title)}el("text",{x:48,y:13,fill:"#b4d2e7","font-size":12},String(hi));el("text",{x:48,y:272,fill:"#b4d2e7","font-size":12},"canonical trial ordinal");$("surfaceData").textContent=data.surface?pretty(data.surface):"No complete two-factor grid surface for this design";$("contrastData").textContent=pretty(data.contrasts||[]);$("chartLabel").textContent=data.metric+" ["+data.unit+"] · red × = missing/failed, not zero · "+(data.interval_reason||"see analysis for interval assumptions")}
function bind(id,fn){const control=$(id);control.onclick=async()=>{if(control.disabled)return;control.disabled=true;try{await fn()}catch(e){error(e)}finally{control.disabled=false}}}
async function init(){registry=await api("/api/evaluators");gallery=await api("/api/gallery");for(const e of registry)option($("evaluator"),e.id,e.id+" v"+e.version);for(let i=0;i<gallery.length;i++)option($("gallery"),i,gallery[i].name);if(gallery.length){setPlan(gallery[0].plan_json);$("guide").textContent=gallery[0].guide} $("gallery").onchange=()=>{const g=gallery[Number($("gallery").value)];setPlan(g.plan_json);$("guide").textContent=g.guide};$("campaign").onchange=()=>{offset=0;refresh().catch(error)};$("filter").onchange=()=>{offset=0;refresh().catch(error)};
$("evaluatorSearch").oninput=()=>{const q=$("evaluatorSearch").value.toLowerCase();$("evaluator").replaceChildren();for(const e of registry.filter(x=>x.id.toLowerCase().includes(q)))option($("evaluator"),e.id,e.id+" v"+e.version)};
bind("openFields",async()=>{const f=await api("/api/exact-fields",{plan_json:readPlan()});for(const [id,key] of [["factorFields","factors"],["metricFields","metrics"],["designFields","design"],["budgetFields","budget"]])$(id).value=f[key]});
bind("applyFields",async()=>{const f=await api("/api/typed-fields",{plan_json:readPlan(),factors_json:$("factorFields").value,metrics_json:$("metricFields").value,design_json:$("designFields").value,budget_json:$("budgetFields").value});setPlan(f.plan_json)});
bind("template",()=>{const e=registry.find(x=>x.id===$("evaluator").value);const g=gallery.find(x=>x.plan.evaluator===e.id);if(!g)throw Error("No built-in template");setPlan(g.plan_json)});bind("apply",apply);bind("inputImport",async()=>{const f=$("inputFile").files[0];if(!f||f.size>700000)throw Error("Select a JSON file up to 700 KB in browser; CLI supports 10 MB");const bytes=new Uint8Array(await f.arrayBuffer());let text="";for(let i=0;i<bytes.length;i+=8192)text+=String.fromCharCode(...bytes.slice(i,i+8192));$("inputRef").textContent=pretty(await api("/api/input",{base64:btoa(text),unit:"1"}))});
bind("sampleInput",async()=>{const g=gallery[Number($("gallery").value)];if(!g.example_input)throw Error("Selected example has no input");$("inputRef").textContent=pretty(await api("/api/input",{base64:btoa(g.example_input),unit:"1"}))});
bind("crossCompare",async()=>{
 const data=await api(query("/api/compare-campaigns",{campaign:campaign(),other:$("otherCampaign").value}));
 $("analysis").textContent=pretty(data);
 $("comparisonView").replaceChildren();
 for(const [label,c] of [["Baseline",data.left_chart],["Treatment",data.right_chart]]){
  const panel=document.createElement("section");const title=document.createElement("h3");title.textContent=label+" · "+c.campaign.slice(0,12);panel.append(title);
  const ns="http://www.w3.org/2000/svg";const svg=document.createElementNS(ns,"svg");svg.setAttribute("viewBox","0 0 300 150");svg.setAttribute("role","img");svg.setAttribute("aria-label",label+" shared-scale response");
  const scale=data.shared_color_scale||[0,1],m=Math.max(1,Math.abs(scale[0]),Math.abs(scale[1])),span=scale[1]/m-scale[0]/m;
  const last=Math.max(1,...c.points.map(p=>p.ordinal));
  for(const p of c.points){const x=15+270*p.ordinal/last;const n=document.createElementNS(ns,p.value===null?"text":"circle");if(p.value===null){n.setAttribute("x",x);n.setAttribute("y",144);n.setAttribute("fill","#ff7b82");n.textContent="×"}else{n.setAttribute("cx",x);n.setAttribute("cy",span?130-110*(p.value/m-scale[0]/m)/span:75);n.setAttribute("r",3);n.setAttribute("fill","#65dec7")}svg.append(n)}
  panel.append(svg);const caption=document.createElement("p");caption.textContent=c.metric+" ["+c.unit+"] · shared range "+scale.join(" to ")+" · red × = missing";panel.append(caption);$("comparisonView").append(panel);
 }
});
bind("sensitivity",async()=>{$("analysis").textContent=pretty(await api(query("/api/sensitivity",{campaign:campaign(),factor:$("sensitivityFactor").value})))});
bind("preview",async()=>{$("previewOut").textContent=pretty(await api("/api/preview",readPlan()))});
bind("freeze",async()=>{const f=await api("/api/freeze",readPlan());$("previewOut").textContent=pretty(f);await refresh(f.campaign)});
bind("load",async()=>setPlan((await api(query("/api/plan",{campaign:campaign()}))).plan_json));
for(const op of ["run","retry"]){bind(op,async()=>{if(op==="retry"&&!confirm("Retry failed/cancelled attempts with original logical seeds?"))return;const cid=campaign();const deadline=Date.now()+15000;for(;;){const execution=await api("/api/execution");if(execution.active===null)break;if(execution.active!==cid||execution.phase==="running"||Date.now()>=deadline)throw Error("Scheduler is still active; wait for its current execution to stop before starting or resuming.");await new Promise(resolve=>setTimeout(resolve,200));}await api("/api/"+op,{campaign:cid,workers:Number($("workers").value)});await refresh()})}
for(const op of ["pause","cancel"]){bind(op,async()=>{if(op==="cancel"&&!confirm("Cancel remaining trials?"))return;await api("/api/"+op,{campaign:campaign()});await refresh()})}
bind("prev",async()=>{offset=Math.max(0,offset-25);await refresh()});bind("next",async()=>{if(offset+25<pageTotal)offset+=25;await refresh()});
bind("attempts",async()=>{$("artifact").textContent=pretty(await api(query("/api/attempts",{campaign:campaign(),limit:100})))});
bind("analyze",async()=>{$("analysis").textContent=pretty(await api(query("/api/analysis",{campaign:campaign()})))});
bind("saveAnalysis",async()=>{const d=await api("/api/record-analysis",{campaign:campaign()});$("analysisParent").value=d.id;$("analysis").textContent=pretty(d)});
bind("analysisHistory",async()=>{$("analysis").textContent=pretty(await api(query("/api/analysis-history",{campaign:campaign()})))});
bind("imported",async()=>{$("analysis").textContent=pretty(await api("/api/imported-observations"))});
bind("chart",async()=>{chart=await api(query("/api/charts",{campaign:campaign()}));zoomStart=0;zoomEnd=1;selectedTrial=null;draw(chart)});
bind("zoomIn",()=>{if(chart){const mid=(zoomStart+zoomEnd)/2;const span=(zoomEnd-zoomStart)/4;zoomStart=mid-span;zoomEnd=mid+span;draw(chart)}});
bind("zoomReset",()=>{zoomStart=0;zoomEnd=1;if(chart)draw(chart)});
bind("provenance",async()=>{$("analysis").textContent=pretty(await api(query("/api/provenance",{campaign:campaign()})))});
bind("reviseAnalysis",async()=>{const parent=$("analysisParent").value;const value=$("analysisPoint").value;const d=await api("/api/revise-analysis",{campaign:campaign(),parent,metric:$("analysisMetric").value||null,point:value===""?null:Number(value),note:$("analysisNote").value});$("analysis").textContent=pretty(d)});
bind("figures",async()=>{const d=await api(query("/api/figures",{campaign:campaign()}));chart=d.data;$("figureList").replaceChildren();for(const f of d.figures){const img=document.createElement("img");img.src="data:image/png;base64,"+f.png;img.alt=f.name+"; exact numeric series in chart data";img.width=600;img.style.maxWidth="100%";$("figureList").append(img)}});
bind("chartData",()=>{$("analysis").textContent=pretty(chart||{})});
bind("compare",async()=>{$("analysis").textContent=pretty(await api(query("/api/compare",{campaign:campaign(),baseline:$("baseline").value,treatment:$("treatment").value,mode:$("contrast").value})))});
await refresh();const poll=setInterval(()=>{if(!refreshPending)refresh().catch(error)},1500);window.addEventListener("pagehide",()=>clearInterval(poll),{once:true})}
init().catch(error);
for(const [id,path,name] of [["exportReport","/api/export-report","research-report.zip"],["exportBundle","/api/export-bundle","research-bundle.zip"]]){
 bind(id,async()=>{
  const response=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json","X-Aether-Token":token},body:JSON.stringify({campaign:campaign()})});
  if(!response.ok){const e=await response.json();throw Error(e.error||"Export failed")}
  const blob=await response.blob();const url=URL.createObjectURL(blob);
  const a=document.createElement("a");a.href=url;a.download=name;document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
 });
}
