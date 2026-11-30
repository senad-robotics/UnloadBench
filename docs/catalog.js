"use strict";
const taskNames = {
  A: "Truck unloading",
  B: "Pallet depalletizing"
};
const carrierNames = {
  iso_20ft: "20 ft container",
  iso_40ft: "40 ft container",
  iso_40ft_hc: "40 ft high-cube container",
  box_truck_7300: "7.3 m box truck",
  trailer_53ft: "53 ft trailer",
  pallet_eur: "EUR pallet",
  pallet_gma: "GMA pallet"
};
const get = id => document.getElementById(id);
const filters = ["query","task","tier","origin"].map(get);
const pageSize = 10;
let index, found=[], current, page=0, copyTimer;

function requestedId() {
  const url=new URL(location.href);
  return url.hash.slice(1) || url.searchParams.get("scene") || "";
}
function sceneUrl(id) {
  const url=new URL(location.href);
  url.searchParams.delete("lang");
  url.searchParams.delete("scene");
  url.hash=id || "";
  return url;
}
function sourceLink(text,url) {
  const a=document.createElement("a");a.href=url;a.textContent=text;return a;
}
function listScenes() {
  const rows=get("rows"), total=Math.ceil(found.length/pageSize);
  get("count").textContent=found.length.toLocaleString("en-US");
  rows.replaceChildren();
  for (const scene of found.slice(page*pageSize,(page+1)*pageSize)) {
    const li=document.createElement("li"), a=sourceLink("",sceneUrl(scene.id)), name=document.createElement("strong"), tier=document.createElement("small");
    a.className="row"; name.textContent=scene.id; tier.textContent="Tier "+scene.tier;
    if (scene.id===current?.id) a.setAttribute("aria-current","true");
    a.append(name,tier);li.append(a);rows.append(li);
    a.addEventListener("click",event=>{
      if (event.button!==0 || event.ctrlKey || event.shiftKey || event.metaKey || event.altKey) return;
      event.preventDefault();
      choose(scene,"pushState");
      rows.querySelector('[aria-current="true"]')?.focus({preventScroll:true});
    });
  }
  get("previous").disabled=page===0;
  get("next").disabled=page+1>=total;
  get("page").textContent=total ? (page+1)+" / "+total : "0 / 0";
}
function displayScene(scene) {
  const sheet=index.sheets[scene.sheet], derived=sheet.origin==="photo_layout";
  const col=scene.tile%sheet.columns, row=Math.floor(scene.tile/sheet.columns);
  get("scene-id").textContent=scene.id;
  get("detail-task").textContent=taskNames[scene.task];
  get("detail-tier").textContent=scene.tier;
  get("items").textContent=scene.items.toLocaleString("en-US");
  get("deck").textContent=scene.length+" × "+scene.width+" m";
  get("carrier").textContent=carrierNames[scene.carrier] || scene.carrier;
  const view=get("plan");
  view.style.backgroundImage='url("assets/'+sheet.file+'")';
  view.style.backgroundSize=(sheet.columns*100)+"% "+(sheet.rows*100)+"%";
  view.style.backgroundPosition=(100*col/(sheet.columns-1))+"% "+(100*row/(sheet.rows-1))+"%";
  view.setAttribute("aria-label",[scene.id,"Top view of cargo footprints",taskNames[scene.task],"Cargo items "+scene.items].join(" · "));
  const terms = derived
    ? "The UnloadBench Authors built this scene from Stacked Carton Dataset (SCD) annotations. The derived layout and preview are licensed under CC BY-NC-SA 4.0."
    : "The UnloadBench Authors created this procedural scene. Noncommercial research use is permitted. Redistribution of the original or modified data requires written permission.";
  get("terms").replaceChildren(terms, " ",sourceLink("License terms",sheet.terms));
  get("credit").replaceChildren();
  get("references").replaceChildren();
  if (derived) {
    get("credit").append(sheet.credit+" The team rectified and scaled the annotated carton faces, composed them into 3-D stacks and settled them in simulation. ",sourceLink("SCD source",sheet.annotations));
    const sources=scene.sections.map(s=>s.dataset+" / "+s.image+" (#"+s.image_id+")");
    get("references").textContent="Source annotation records · "+sources.join(" · ");
  }
  get("sheet-notice").replaceChildren("The preview projects the oriented cargo shapes onto the carrier and shades them by height. Preview sheet ",sourceLink(sheet.file,"assets/"+sheet.file)," uses the scene terms above.");
  get("copy-fallback").hidden=true;
  clearTimeout(copyTimer);get("copy").textContent="Copy scene link";
}
function choose(scene,historyMethod) {
  current=scene;
  const at=found.indexOf(scene);
  if (at>=0) page=Math.floor(at/pageSize);
  if (historyMethod && sceneUrl(scene?.id).href!==location.href)
    history[historyMethod](null,"",sceneUrl(scene?.id));
  get("detail").hidden=!scene;
  get("notice").hidden=Boolean(scene);
  get("notice").textContent=scene?"":"No scenes match these filters.";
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
  if (!index) return;
  const id=requestedId();
  const target=index.scenes.find(s=>s.id===id);
  if (id && !target) {
    const url=sceneUrl(id);
    if (url.href!==location.href) history.replaceState(null,"",url);
    found=index.scenes.filter(matches);page=0;choose(null);
    get("notice").textContent="This scene ID is missing from the catalog. "+id;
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
get("copy").addEventListener("click",async()=>{
  const url=sceneUrl(current.id).href;
  try {
    await navigator.clipboard.writeText(url);
    get("copy").textContent="Link copied";
    clearTimeout(copyTimer);copyTimer=setTimeout(()=>{get("copy").textContent="Copy scene link";},1500);
  } catch {
    get("copy-fallback").hidden=false;get("link").value=url;get("link").focus();get("link").select();
  }
});
window.addEventListener("popstate",navigate);
window.addEventListener("hashchange",navigate);
fetch("assets/scene-index.json").then(response=>{
  if (!response.ok) throw Error("index unavailable");return response.json();
}).then(data=>{index=data;get("browser").hidden=false;navigate();}).catch(()=>{get("notice").textContent="The scene index could not be loaded. Reload the page to try again.";});
