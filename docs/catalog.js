"use strict";
const ui = {
  en: {
    title:"Test scene catalog",intro:"Explore the cargo layout, carrier and source of each of the 1,000 released scenes.",
    download:"Download scene geometry",find:"Find a scene",task:"Task",tier:"Tier",origin:"Origin",allTasks:"Both tasks",allTiers:"All tiers",allOrigins:"All origins",
    A:"Truck unloading",B:"Pallet depalletizing",procedural:"Procedural",photo_layout:"SCD-derived",view:"Top view of cargo footprints",
    legend:"Lighter footprints have higher top surfaces within this scene.",deck:"Carrier footprint",items:"Cargo items",source:"Source and reuse",
    copy:"Copy scene link",copied:"Link copied",link:"Scene link",results:"Matching scenes",previous:"Previous",next:"Next",loading:"Loading the scene index…",
    error:"The scene index could not be loaded. Reload the page to try again.",empty:"No scenes match these filters.",unknown:"This scene ID is missing from the catalog.",
    proceduralTerms:"The UnloadBench Authors created this procedural scene. Noncommercial research use is permitted. Redistribution of the original or modified data requires written permission.",
    photoTerms:"The UnloadBench Authors built this scene from Stacked Carton Dataset (SCD) annotations. The derived layout and preview are licensed under CC BY-NC-SA 4.0.",
    projection:"The preview projects the oriented cargo shapes onto the carrier and shades them by height.",terms:"License terms",scd:"SCD source",
    scdChanges:"The team rectified and scaled the annotated carton faces, composed them into 3-D stacks and settled them in simulation.",
    images:"Source annotation records",sheet:"Preview sheet",sameTerms:"uses the scene terms above.", tierShort:"Tier",
    iso_20ft:"20 ft container",iso_40ft:"40 ft container",iso_40ft_hc:"40 ft high-cube container",box_truck_7300:"7.3 m box truck",
    trailer_53ft:"53 ft trailer",pallet_eur:"EUR pallet",pallet_gma:"GMA pallet"
  },
  "zh-CN": {
    title:"测试场景目录",intro:"浏览全部 1,000 个已发布场景，查看货物布局、运输载体和数据来源。",
    download:"下载场景几何数据",find:"查找场景编号",task:"任务",tier:"难度",origin:"来源",allTasks:"全部任务",allTiers:"全部难度",allOrigins:"全部来源",
    A:"货车卸货",B:"托盘拆垛",procedural:"程序生成",photo_layout:"源自 SCD 标注",view:"货物轮廓俯视图",
    legend:"颜色由深到浅表示此场景中货物的最高点由低到高。",deck:"载体底面尺寸",items:"货物件数",source:"来源与使用条款",
    copy:"复制场景链接",copied:"已复制链接",link:"场景链接",results:"匹配场景",previous:"上一页",next:"下一页",loading:"正在加载场景索引…",
    error:"场景索引未能加载，请刷新页面重试。",empty:"没有符合这些条件的场景。",unknown:"目录中没有此场景编号。",
    proceduralTerms:"此场景由 UnloadBench 作者团队通过程序生成。可用于非商业研究。重新分发原始或修改后的数据须事先取得书面许可。",
    photoTerms:"UnloadBench 作者团队使用 Stacked Carton Dataset（SCD）标注构建了此场景。派生布局与预览采用 CC BY-NC-SA 4.0 许可。",
    projection:"预览将带有姿态的货物轮廓投影到载体平面，并按高度着色。",terms:"许可条款",scd:"SCD 数据来源",
    scdChanges:"团队对纸箱面的标注进行透视校正和缩放，组合为三维货垛，随后在物理仿真中沉降至稳定状态。",
    images:"对应标注记录",sheet:"预览图集",sameTerms:"适用上述场景条款。",tierShort:"难度",
    iso_20ft:"20 英尺集装箱",iso_40ft:"40 英尺集装箱",iso_40ft_hc:"40 英尺高柜",box_truck_7300:"7.3 米厢式货车",
    trailer_53ft:"53 英尺挂车",pallet_eur:"欧标托盘",pallet_gma:"美标托盘"
  }
};
const get = id => document.getElementById(id);
const filters = ["query","task","tier","origin"].map(get);
const pageSize = 10;
let index, found=[], current, page=0, copyTimer;
let lang = getLanguage();

function getLanguage() {
  return new URL(location.href).searchParams.get("lang")==="zh-CN" ? "zh-CN" : "en";
}
function requestedId() {
  const url=new URL(location.href);
  return url.hash.slice(1) || url.searchParams.get("scene") || "";
}
function sceneUrl(id) {
  const url=new URL(location.href);
  url.searchParams.set("lang",lang);
  url.searchParams.delete("scene");
  url.hash=id || "";
  return url;
}
function sourceLink(text,url) {
  const a=document.createElement("a");a.href=url;a.textContent=text;return a;
}
function translate() {
  document.documentElement.lang=lang;
  document.title=ui[lang].title+" · UnloadBench";
  get("home").href="./?lang="+lang;
  document.querySelectorAll("[data-text]").forEach(el=>{el.textContent=ui[lang][el.dataset.text];});
  document.querySelectorAll("[data-lang]").forEach(el=>el.setAttribute("aria-pressed",String(el.dataset.lang===lang)));
}
function listScenes() {
  const t=ui[lang], rows=get("rows"), total=Math.ceil(found.length/pageSize);
  get("count").textContent=found.length.toLocaleString(lang);
  rows.replaceChildren();
  for (const scene of found.slice(page*pageSize,(page+1)*pageSize)) {
    const li=document.createElement("li"), a=sourceLink("",sceneUrl(scene.id)), name=document.createElement("strong"), tier=document.createElement("small");
    a.className="row"; name.textContent=scene.id; tier.textContent=t.tierShort+" "+scene.tier;
    if (scene.id===current?.id) a.setAttribute("aria-current","true");
    a.append(name,tier);li.append(a);rows.append(li);
    a.addEventListener("click",event=>{
      if (event.button!==0 || event.ctrlKey || event.shiftKey || event.metaKey || event.altKey) return;
      event.preventDefault();
      choose(scene,"pushState");
    });
  }
  get("previous").disabled=page===0;
  get("next").disabled=page+1>=total;
  get("page").textContent=total ? (page+1)+" / "+total : "0 / 0";
}
function displayScene(scene) {
  const t=ui[lang], sheet=index.sheets[scene.sheet], derived=sheet.origin==="photo_layout";
  const col=scene.tile%sheet.columns, row=Math.floor(scene.tile/sheet.columns);
  get("scene-id").textContent=scene.id;
  get("detail-task").textContent=t[scene.task];
  get("detail-tier").textContent=scene.tier;
  get("items").textContent=scene.items.toLocaleString(lang);
  get("deck").textContent=scene.length+" × "+scene.width+" m";
  get("carrier").textContent=t[scene.carrier] || scene.carrier;
  const view=get("plan");
  view.style.backgroundImage='url("assets/'+sheet.file+'")';
  view.style.backgroundSize=(sheet.columns*100)+"% "+(sheet.rows*100)+"%";
  view.style.backgroundPosition=(100*col/(sheet.columns-1))+"% "+(100*row/(sheet.rows-1))+"%";
  view.setAttribute("aria-label",[scene.id,t.view,t[scene.task],t.items+" "+scene.items].join(" · "));
  get("terms").replaceChildren(derived?t.photoTerms:t.proceduralTerms," ",sourceLink(t.terms,sheet.terms));
  get("credit").replaceChildren();
  get("references").replaceChildren();
  if (derived) {
    get("credit").append(sheet.credit+" "+t.scdChanges+" ",sourceLink(t.scd,sheet.annotations));
    const sources=scene.sections.map(s=>s.dataset+" / "+s.image+" (#"+s.image_id+")");
    get("references").textContent=t.images+" · "+sources.join(" · ");
  }
  get("sheet-notice").replaceChildren(t.projection+" "+t.sheet+" ",sourceLink(sheet.file,"assets/"+sheet.file)," "+t.sameTerms);
  get("copy-fallback").hidden=true;
  clearTimeout(copyTimer);get("copy").textContent=t.copy;
}
function choose(scene,historyMethod) {
  current=scene;
  const at=found.indexOf(scene);
  if (at>=0) page=Math.floor(at/pageSize);
  if (historyMethod && sceneUrl(scene?.id).href!==location.href)
    history[historyMethod](null,"",sceneUrl(scene?.id));
  get("detail").hidden=!scene;
  get("notice").hidden=Boolean(scene);
  get("notice").textContent=scene?"":ui[lang].empty;
  if (scene) displayScene(scene);
  listScenes();
}
function matches(s) {
  return (!get("query").value || s.id.includes(get("query").value.trim().toLowerCase())) &&
    (!get("task").value || s.task===get("task").value) &&
    (!get("tier").value || String(s.tier)===get("tier").value) &&
    (!get("origin").value || index.sheets[s.sheet].origin===get("origin").value);
}
function filter() {
  found=index.scenes.filter(matches);
  page=0;
  choose(found.includes(current)?current:found[0],"replaceState");
}
function navigate() {
  lang=getLanguage();translate();
  if (!index) return;
  const id=requestedId();
  const target=index.scenes.find(s=>s.id===id);
  if (id && !target) {
    found=index.scenes.filter(matches);page=0;choose(null);
    get("notice").textContent=ui[lang].unknown+" "+id;
    return;
  }
  if (target && !matches(target)) filters.forEach(f=>{f.value="";});
  found=index.scenes.filter(matches);
  choose(target || found[0],"replaceState");
}
filters.forEach(el=>el.addEventListener(el.type==="search"?"input":"change",()=>{if(index)filter();}));
for (const [id,step] of [["previous",-1],["next",1]]) {
  get(id).addEventListener("click",()=>{page+=step;listScenes();});
}
document.querySelectorAll("[data-lang]").forEach(el=>el.addEventListener("click",()=>{
  lang=el.dataset.lang;
  history.replaceState(null,"",sceneUrl(current?.id || requestedId()));
  translate();if(index){if(current)displayScene(current);else get("notice").textContent=ui[lang].empty;listScenes();}
}));
get("copy").addEventListener("click",async()=>{
  const url=sceneUrl(current.id).href;
  try {
    await navigator.clipboard.writeText(url);
    get("copy").textContent=ui[lang].copied;
    clearTimeout(copyTimer);copyTimer=setTimeout(()=>{get("copy").textContent=ui[lang].copy;},1500);
  } catch {
    get("copy-fallback").hidden=false;get("link").value=url;get("link").focus();get("link").select();
  }
});
window.addEventListener("popstate",navigate);
window.addEventListener("hashchange",navigate);
translate();
fetch("assets/scene-index.json").then(response=>{
  if (!response.ok) throw Error("index unavailable");return response.json();
}).then(data=>{index=data;get("browser").hidden=false;navigate();}).catch(()=>{get("notice").textContent=ui[lang].error;});
