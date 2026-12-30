"use strict";
const $ = s => document.querySelector(s);
const esc = value => String(value).replace(/[&<>"']/g, c =>
  ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const paths = {
  download:"M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  upload:"M12 16V4m-5 5 5-5 5 5M4 15v5h16v-5",
  down:"m6 9 6 6 6-6", right:"m9 6 6 6-6 6", close:"M6 6l12 12M6 18 18 6",
  error:"M8 2h8l6 6v8l-6 6H8l-6-6V8ZM12 7v6m0 4h.01",
  warning:"M12 3 2 21h20L12 3Zm0 6v5m0 3h.01",
  saving:"M4 5h16v15H4zM4 9h16m-6 4h6v4h-6zM7 5l9-3 1 3",
  info:"M3 5h18M3 12h12M3 19h7m6-1 3 3 3-3m-3 2V9",
  chip:"M5 5h14v14H5zM9 9h6v6H9ZM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14 0h3m-3-6h3",
  fit:"M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6", plus:"M5 12h14M12 5v14", minus:"M5 12h14",
  copy:"M9 9h11v12H9ZM5 15H3V3h11v2"
};
function icon(name, size=17) {
  return `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[name]}"/></svg>`;
}
document.querySelectorAll("[data-icon]").forEach(el => el.innerHTML=icon(el.dataset.icon));

let source, result, examples, selected, filter="all", zoom=1, sequence=0, timer;
const labels = {error:"高危",warning:"提醒",saving:"降本",info:"归并"};
const colors = {error:"#ff867e",warning:"#ffc376",saving:"#60e1b1",info:"#85badc"};
const names = ["ESP32-S3","STM32","RP2040","PD 诱骗","RS485","CAN 隔离","Buck 电源",
  "RS485 Modbus","USB-C PD","USB2 差分","RS485 工业","以太网热"];

function toast(text) {
  $("#toast").textContent=text;
  $("#toast").hidden=false;
  clearTimeout(timer);
  timer=setTimeout(()=>$("#toast").hidden=true,3000);
}
async function api(path, data, file=false) {
  const r=await fetch("/api/"+path, data ? {
    method:"POST",headers:{"Content-Type":"application/json"}, body:JSON.stringify(data)
  } : {});
  if (!r.ok) throw Error((await r.json()).error || "无法读取结果");
  return file ? r.blob() : r.json();
}
async function load(data) {
  const seq=++sequence;
  const next=await api("audit",data);
  if (seq!==sequence) return;
  source=data;
  result=next;
  const {board,counts,cost,findings,wired,nets}=next;
  const index=examples.findIndex(e=>e.id===data.example);
  $("#examples").innerHTML=examples.map((ex,i)=>`<button data-case="${i}" class="${index===i?"selected":""}" aria-pressed="${index===i}" title="${esc(ex.title)}">${esc(names[i] || ex.title.slice(0,8))}</button>`).join("");
  $("#title").textContent=board.title || "本地工程";
  $("#meta").innerHTML=`<b>${index<0?"本地工程":"示例工程 0"+(index+1)+" / "+String(examples.length).padStart(2,"0")}</b>${board.components.length} 个器件 <span>·</span> ${nets} 个网络 <span>·</span> ${!wired?"未提供引脚表":wired+" 件有引脚表"}`;
  const stats=[
    ["error","高危问题",counts.error,"优先修复"],
    ["warning","设计提醒",counts.warning,"建议复核"],
    ["saving","预计节省","¥"+Number(cost.saved.toFixed(2)),cost.swaps.length+" 款可替换"],
    ["info","料种缩减",cost.reduction_pct+"%",cost.before+" → "+cost.after+" 款"]
  ];
  $("#stats").innerHTML=stats.map(([k,title,v,note])=>`<button class="stat ${k}" data-filter="${k}" title="${note}"><span class="symbol">${icon(k,23)}</span><span><label>${title}</label><strong>${v}</strong></span><small>${note}</small></button>`).join("");
  $("#total").textContent=findings.length;
  applyFilter("all");
}
function applyFilter(key) {
  filter=key;
  const {findings,counts}=result;
  $("#filters").innerHTML=Object.entries({all:"全部",...labels}).map(([k,v])=>`<button class="${k===key?"selected":""}" aria-pressed="${k===key}" data-filter="${k}">${v}<span>${k==="all"?findings.length:counts[k]}</span></button>`).join("");
  const rows=findings.map((f,i)=>({f,i})).filter(({f})=>key==="all"||f.level===key);
  $("#findings").innerHTML=rows.map(({f,i})=>`<button data-id="${i}" class="finding ${f.level}">
    <span class="icon">${icon(f.level)}</span><span><b>${esc(f.title)}</b>
    <small><em>${f.code}</em>${esc(f.refs.slice(0,4).join(", "))}${f.refs.length>4?" …":""}${f.net?" · "+esc(f.net):""}</small></span>${icon("right",15)}</button>`).join("") ||
    '<div class="empty">当前分类无发现</div>';
  $("#findings").scrollTop=0;
  select(rows[0]?.i);
}
function select(i,scroll=false) {
  selected=result.findings[i];
  document.querySelectorAll(".finding").forEach(el=>{
    const current=Number(el.dataset.id)===i;
    el.classList.toggle("selected",current);
    el.setAttribute("aria-pressed",current);
  });
  zoom=1;
  plot();
  const f=selected;
  if (!f) {
    $("#detail").innerHTML='<div class="empty">当前分类无发现。请确认已提供所需网络和额定值。</div>';
    return;
  }
  const patch=esc(JSON.stringify(f.patch,null,2)).replace(/^(\s*&quot;.*?&quot;):/gm,"<span>$1</span>:");
  const calculation=f.calculation ? `<details class="calculation"><summary>展开电气计算公式</summary><pre>${esc(JSON.stringify(f.calculation,null,2))}</pre></details>` : "";
  $("#detail").innerHTML=`<div class="${f.level}">
    <div class="tag"><span class="badge">${labels[f.level]}</span>${f.code} <span>·</span> ${esc(f.refs.join(", "))}</div>
    <h3>${esc(f.title)}</h3><p>${esc(f.evidence)}</p><p><strong>修复建议</strong>${esc(f.fix)}</p>${calculation}
    </div><div class="snippet"><div>建议变更 · JSON<span class="snippetActions"><button class="copy" id="expandPatch" aria-expanded="false">展开</button><button class="copy" id="copy"><span class="copyIcon">${icon("copy",14)}</span><span class="copyLabel">复制</span></button></span></div><pre id="patch" tabindex="0">${patch}</pre></div>`;
  $("#expandPatch").onclick=()=>{
    const pre=$("#patch"), expanded=pre.classList.toggle("expanded");
    $("#expandPatch").textContent=expanded?"收起":"展开";
    $("#expandPatch").setAttribute("aria-expanded",expanded);
  };
  $("#copy").onclick=async()=>{
    try {
      await navigator.clipboard.writeText(JSON.stringify(f.patch,null,2));
      $("#copy .copyLabel").textContent="已复制";
    } catch { toast("请在建议框中选择并复制文本"); }
  };
  if (scroll && matchMedia("(max-width:740px)").matches) $(".right").scrollIntoView({block:"start"});
}

// A connectivity diagram, deliberately not a copper or footprint reconstruction.
function glyph(p,x,y,focus,tone) {
  let body="", w=54,h=39;
  const pin=(a,b,c,d)=>`<rect x="${a}" y="${b}" width="${c}" height="${d}" rx="1.4" fill="#d9b376"/>`;
  const chip=(a,b,c,d,color="#17262c")=>`<rect x="${a}" y="${b}" width="${c}" height="${d}" rx="3" fill="${color}" stroke="#799893" stroke-width="1"/>`;
  if (p.kind==="usbc") {
    w=66; h=58;
    for(let j=0;j<10;j++) body+=pin(17,j*4-19,13,2.4);
    body+=chip(-28,-25,49,50,"#8c9b99")+chip(-30,-21,12,42,"#263435")+
      chip(-12,-17,24,34,"#576766")+pin(-6,-11,4,22)+pin(2,-11,4,22);
  } else if (["resistor","capacitor","polar","tantalum","electrolytic","diode"].includes(p.kind)){
    w=40;h=21;
    const fill=["polar","capacitor","tantalum","electrolytic"].includes(p.kind)?"#b08957":"#222f35";
    body=pin(-18,-8,12,16)+pin(6,-8,12,16)+chip(-10,-8,20,16,fill);
    if (p.pins["+"]) body+='<path d="M-6 -5v10" stroke="#fff2bd" stroke-width="3"/>';
  } else if (p.kind==="ldo") {
    body=pin(-14,-20,28,13)+[-16,-2,12].map(a=>pin(a,8,5,12)).join("")+chip(-21,-11,42,23);
  } else {
    const mark=p.value.split(/[- ]/)[0] || p.ref;
    const labelWidth=Math.max(54,Math.min(132,18+mark.length*6.4));
    if (p.kind==="mcu"){w=Math.max(86,labelWidth);h=72}else w=labelWidth;
    const dx=w/2-7,dy=h/2-6;
    for(let a=-dy+4;a<dy-2;a+=6) body+=pin(-dx-7,a,8,3)+pin(dx-1,a,8,3);
    if (p.kind==="mcu") for(let a=-dx+5;a<dx-2;a+=6) body+=pin(a,-dy-6,3,7)+pin(a,dy-1,3,7);
    body+=chip(-dx,-dy,2*dx,2*dy)+'<circle cx="'+(-dx+5)+'" cy="'+(-dy+5)+'" r="2" fill="#849493"/>';
    const size=mark.length>12?8:mark.length>9?9:10;
    body+=`<text fill="#c3d0cc" font-size="${size}" text-anchor="middle" y="4">${esc(mark)}</text>`;
  }
  const outline=focus?`<rect x="${-w/2-6}" y="${-h/2-6}" width="${w+12}" height="${h+12}" rx="7" fill="${tone}" fill-opacity=".16" stroke="${tone}" stroke-width="2.5"/>`:"";
  const labelY=h/2+21, labelWidth=Math.max(w+10,16+p.ref.length*9);
  const label=`<rect class="part-label-bg" x="${-labelWidth/2}" y="${labelY-14}" width="${labelWidth}" height="20" rx="3" fill="#123b35" fill-opacity=".96"/>`+
    `<text class="part-label" text-anchor="middle" font-size="15" font-weight="600" fill="${focus?tone:"#e3efdf"}" y="${labelY}" stroke="#10332f" stroke-width="4" paint-order="stroke">${esc(p.ref)}</text>`;
  return `<g class="part part-${esc(p.kind)}" transform="translate(${x},${y})"><title>${esc(p.ref+" · "+p.value+" · "+p.footprint+" · "+p.lcsc)}</title>${outline}${body}${label}</g>`;
}

function plot() {
  const svg=$("#board");
  const refs=new Set(selected?.refs || []), tone=colors[selected?.level] || colors.info;
  const parts=result.board.components.filter(p=>!p.dnp);
  const focus=parts.filter(p=>refs.has(p.ref));
  const visible=parts.length<=18?parts:[...focus,...parts.filter(p=>!refs.has(p.ref))].slice(0,18);
  const xy=visible.every(p=>p.position);
  const xs=visible.map(p=>p.position?.x??0), ys=visible.map(p=>p.position?.y??0);
  const norm=(v,values)=>Math.max(...values)===Math.min(...values) ? 0.5 : (v-Math.min(...values))/(Math.max(...values)-Math.min(...values));
  const coords=visible.map((p,i)=>({
    p,x:xy?114+572*norm(xs[i],xs):115+(i%6)*114,
    y:xy?60+162*norm(ys[i],ys):60+80*Math.floor(i/6)
  }));
  // Keep near colocated labels visible. This is a schematic projection only.
  const placed=[];
  const footprint=p=>p.kind==="mcu"?[Math.max(100,18+(p.value||p.ref).split(/[- ]/)[0].length*6.4),95]:p.kind==="usbc"?[80,84]:
    ["resistor","capacitor","polar","tantalum","electrolytic","diode"].includes(p.kind)?[52,46]:[Math.max(66,28+(p.value||p.ref).split(/[- ]/)[0].length*6.4),65];
  for (const c of [...coords].sort((a,b)=>footprint(b.p)[0]-footprint(a.p)[0])) {
    const [w,h]=footprint(c.p);
    const fits=(x,y)=>x>=62+w/2 && x<=738-w/2 && y>=20+h/2-10 && y<=270-h/2-8 &&
      placed.every(t=>Math.abs(t.x-x)>=(t.w+w)/2 || Math.abs(t.y-y)>=(t.h+h)/2);
    if(!fits(c.x,c.y)){
      let best=Infinity,pos;
      for(let x=90;x<=710;x+=5) for(let y=42;y<=238;y+=5){
        const d=(x-c.x)**2+(y-c.y)**2;
        if(d<best && fits(x,y)){best=d;pos={x,y}}
      }
      if(pos) Object.assign(c,pos);
    }
    placed.push({...c,w,h});
  }
  const target=coords.find(t=>refs.has(t.p.ref));
  const width=800/zoom,height=300/zoom;
  const center=(x,w,max)=>Math.max(0,Math.min(max-w,x-w/2));
  svg.setAttribute("viewBox",[center(target?.x??400,width,800),center(target?.y??150,height,300),width,height].join(" "));
  const nets=new Map();
  for(const c of coords) for(const net of new Set(Object.values(c.p.pins))){
    if (!net || net==="GND" || net==="VSS") continue;
    if(!nets.has(net)) nets.set(net,[]);
    nets.get(net).push(c);
  }
  let tracks="",idx=0;
  for(const [net,points] of nets){
    points.sort((a,b)=>a.x-b.x);
    const hot=net===selected?.net;
    for(let i=1;i<points.length;i++){
      const a=points[i-1],b=points[i],mx=(a.x+b.x)/2+(idx%5-2)*6;
      const color=hot?tone:idx%2?"#cc9a57":"#4da68a";
      tracks+=`<path d="M${a.x} ${a.y} H${mx} V${b.y} H${b.x}" fill="none" stroke-linejoin="round" stroke="${color}" opacity="${hot?1:.68}" stroke-width="${hot?4:2.5}"><title>${esc(net)}</title></path><circle cx="${mx}" cy="${b.y}" r="3" fill="#122f2c" stroke="${color}" stroke-width="1.5"/>`;
    }
    idx++;
  }
  const holes=[[66,37],[734,37],[66,263],[734,263]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="10" fill="#101d22" stroke="#c29b61" stroke-width="5"/>`).join("");
  svg.innerHTML=`<rect x="42" y="13" width="716" height="274" rx="18" fill="#123b35" stroke="#538372" stroke-width="2"/>
    <rect x="50" y="21" width="700" height="258" rx="12" fill="none" stroke="#326154"/>
    ${holes}${tracks}${coords.map(({p,x,y})=>glyph(p,x,y,refs.has(p.ref),tone)).join("")}`;
  $("#plotMode").textContent=xy?"按中心坐标示意":"自动排列示意";
  $("#legend").innerHTML=`<b class="${selected?.level||"info"}">${esc(focus.map(p=>p.ref).slice(0,4).join(" / ")||"—")}</b>
    <span>${esc(focus[0]?.value || "未匹配器件")}</span><span>${esc(focus[0]?.footprint || "")}</span>
    <span>${parts.length>18?"局部 · ":""}网络示意 · 非实际走线</span>`;
}


function menu(open) {
  $("#menu").hidden=!open;
  $("#openExport").setAttribute("aria-expanded",open);
}
$("#openExport").onclick=()=>menu($("#menu").hidden);
document.addEventListener("keydown",e=>{if(e.key==="Escape") menu(false)});
document.addEventListener("click",async e=>{
  if (!e.target.closest(".export")) menu(false);
  const btn=e.target.closest("button");
  if (!btn) return;
  const data=btn.dataset;
  if ("close" in data) btn.closest("dialog").close();
  try {
    if ("case" in data) await load({example:examples[data.case].id});
    if ("id" in data) select(Number(data.id),true);
    if ("filter" in data) applyFilter(data.filter);
    if ("format" in data) {
      menu(false);
      const blob=await api("export/"+data.format,source,true);
      const link=document.createElement("a");
      link.href=URL.createObjectURL(blob);
      link.download="circuitguard."+data.format;
      link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),30000);
    }
  } catch(err) {toast(err.message)}
});
$("#clear").onclick=()=>applyFilter("all");
$("#minus").onclick=()=>{zoom=Math.max(1,zoom-.5);plot()};
$("#plus").onclick=()=>{zoom=Math.min(3,zoom+.5);plot()};
$("#fit").onclick=()=>{zoom=1;plot()};
$("#rules").onclick=()=>$("#rulesDialog").showModal();
for (const field of document.querySelectorAll('input[type=file]')){
  const area=document.createElement("span"),caption=document.createElement("span");
  area.className="file";
  caption.textContent="选择文件";
  field.before(area);
  area.append(field,caption);
  field.onchange=()=>caption.textContent=field.files[0]?.name||"选择文件";
}
$("#openImport").onclick=()=>$("#importDialog").showModal();
$("#importForm").onsubmit=async e=>{
  e.preventDefault();
  $("#error").textContent="";
  try {
    const data={};
    let bytes=0;
    for(const [key,item] of new FormData(e.target)) {
      if (key==="fee") { data.fee=Number(item);continue; }
      if (!item.name) continue;
      bytes+=item.size;
      if(bytes>4194304) throw Error("请将输入文件控制在 4 MiB 内");
      const raw=await item.arrayBuffer();
      let text;
      try {text=new TextDecoder("utf-8",{fatal:true}).decode(raw)}
      catch {text=new TextDecoder("gb18030",{fatal:true}).decode(raw)}
      data[key]=key.endsWith("_csv")?text:JSON.parse(text);
    }
    await load(data);
    $("#importDialog").close();
    toast("本地审查完成");
  } catch(err) {$("#error").textContent=err.message}
};
async function init() {
  examples=await api("examples");
  const {rules}=await api("rules");
  $("#ruleCount").textContent=rules.length;
  $("#registry").innerHTML=rules.map(r=>`<div class="${r.level}"><b>${esc(r.code)}</b>${esc(r.title)}<p>${esc(r.fix)}</p></div>`).join("");
  await load({example:examples[0].id});
}
init().catch(err=>toast(err.message));
