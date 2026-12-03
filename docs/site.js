"use strict";

const affiliationDetails = document.querySelector(".affiliation-details");
const compactHeader = window.matchMedia("(max-width: 530px)");
function showAffiliations() {
  affiliationDetails.open = !compactHeader.matches;
}
showAffiliations();
compactHeader.addEventListener("change", showAffiliations);

const film = document.querySelector(".paper-film > video");
const cover = document.querySelector(".film-cover");
film.hidden = true;
cover.hidden = false;

// The top picture plays a short silent loop of the film where motion is welcome and data is not being saved.
const loop = cover.querySelector(".film-loop");
if (loop && !window.matchMedia("(prefers-reduced-motion: reduce)").matches && !(navigator.connection && navigator.connection.saveData)) {
  loop.addEventListener("playing", () => loop.classList.add("on"), {once: true});
  loop.src = loop.dataset.src;
  const run = () => { if (!cover.hidden) loop.play().catch(() => {}); };
  if ("IntersectionObserver" in window) new IntersectionObserver(entries => { if (entries[entries.length - 1].isIntersecting) run(); else loop.pause(); }, {threshold: .1}).observe(cover);
  else run();
}

cover.addEventListener("click", () => {
  if (loop) loop.pause();
  cover.hidden = true;
  film.hidden = false;
  film.focus({ preventScroll: true });
  film.play().catch(() => {
    // Native controls remain available when the browser requires another gesture.
  });
});

const copyButton = document.getElementById("copy-citation");
copyButton.hidden = false;
copyButton.addEventListener("click", async () => {
  const citation = document.getElementById("bibtex");
  const status = document.getElementById("copy-status");
  try {
    await navigator.clipboard.writeText(citation.textContent);
    status.textContent = "Citation copied.";
  } catch {
    const range = document.createRange();
    range.selectNodeContents(citation);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    status.textContent = "Citation selected. Use your device’s copy command.";
  }
});

// ---- robots: the benchmark's machines as 3-D models, each doing one recorded pick; loaded when the row comes near, turned by dragging.
// The pick plays once and its last frame is held (the carton lies on the conveyor); then the clip starts again.
const robotViews = [...document.querySelectorAll(".robot-view[data-robot]")];
if (robotViews.length) {
  const canDraw = (() => { try { const c = document.createElement("canvas"); return Boolean(c.getContext("webgl2") || c.getContext("webgl")); } catch { return false; } })();
  const hint = document.querySelector("#robot-hint span");
  const still = () => { if (hint) hint.remove(); };
  const mount = () => import("./assets/vendor/model-viewer.min.js").then(() => {
    for (const box of robotViews) {
      const viewer = document.createElement("model-viewer"), poster = box.querySelector(".poster");
      for (const [k, v] of Object.entries({"camera-controls":"", "disable-zoom":"", "disable-pan":"", "auto-rotate":"", "auto-rotate-delay":"1200", "rotation-per-second":"8deg", "interaction-prompt":"none",
        "shadow-intensity":"1", "shadow-softness":"1", exposure:"1.05", "tone-mapping":"neutral", "environment-image":"neutral", "camera-orbit":"40deg 70deg auto", "min-camera-orbit":"auto 25deg auto",
        "max-camera-orbit":"auto 86deg auto", "field-of-view":"24deg", "touch-action":"pan-y", loading:"eager", "aria-label":"3-D model: " + poster.querySelector("img").alt})) viewer.setAttribute(k, v);
      if (box.dataset.orbit) viewer.setAttribute("camera-orbit", box.dataset.orbit);
      viewer.style.opacity = "0";
      let waiting = false;
      const start = () => { viewer.currentTime = 0; viewer.play({repetitions: 1}); };
      const again = () => {
        if (waiting) return;
        waiting = true;
        setTimeout(() => {
          viewer.style.transition = "opacity .16s";
          viewer.style.opacity = "0";
          setTimeout(() => { start(); viewer.style.opacity = "1"; waiting = false; }, 170);
        }, 2400);
      };
      viewer.addEventListener("finished", again);
      viewer.addEventListener("load", () => {
        viewer.style.opacity = "1"; poster.hidden = true;
        const clips = viewer.availableAnimations || [];
        if (!clips.length || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
        viewer.animationName = clips[0];
        (viewer.updateComplete || Promise.resolve()).then(start);                            // (after the clip is chosen: choosing it starts a looping play of its own)
        setInterval(() => { if (!waiting && viewer.duration > 0 && viewer.currentTime >= viewer.duration - 0.05) again(); }, 500);   // (should the end go unreported)
      });
      viewer.addEventListener("error", () => { viewer.remove(); poster.hidden = false; });
      box.append(viewer);
      viewer.src = "assets/robots/" + box.dataset.robot + ".glb";
    }
  }).catch(still);
  if (!canDraw) still();
  else if ("IntersectionObserver" in window) {
    const watch = new IntersectionObserver(entries => { if (entries.some(e => e.isIntersecting)) { watch.disconnect(); mount(); } }, {rootMargin: "600px 0px"});
    watch.observe(document.getElementById("robot-row"));
  } else mount();
}

const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
// Calls fn once when the element comes near the viewport.
function near(element, fn, margin) {
  if (!("IntersectionObserver" in window)) { fn(); return; }
  const watch = new IntersectionObserver(entries => { if (entries.some(e => e.isIntersecting)) { watch.disconnect(); fn(); } }, {rootMargin: margin || "400px 0px"});
  watch.observe(element);
}

// ---- the walls of all test scenes: the scene under the pointer is named, and opens in the catalog
for (const wall of document.querySelectorAll(".wall[data-family]")) {
  const view = wall.querySelector(".wall-view"), image = view.querySelector("img"), family = wall.dataset.family;
  const pick = document.createElement("span"), tip = document.createElement("span");
  pick.className = "pick"; tip.className = "tip"; pick.hidden = tip.hidden = true; view.append(pick, tip);
  const tile = event => {
    const box = image.getBoundingClientRect();
    const column = Math.min(24, Math.max(0, Math.floor((event.clientX - box.left) / box.width * 25))), row = Math.min(19, Math.max(0, Math.floor((event.clientY - box.top) / box.height * 20)));
    return {column, row, id: family + "-" + String(row * 25 + column + 1).padStart(4, "0")};
  };
  image.addEventListener("pointermove", event => {
    const {column, row, id} = tile(event);
    pick.style.left = (column * 4) + "%"; pick.style.top = (row * 5) + "%";
    tip.textContent = id + " · tier " + Math.floor(row / 5); tip.style.left = Math.min(92, Math.max(8, column * 4 + 2)) + "%"; tip.style.top = (row * 5) + "%";
    pick.hidden = tip.hidden = false;
  });
  image.addEventListener("pointerleave", () => { pick.hidden = tip.hidden = true; });
  image.addEventListener("click", event => { location.href = "catalog.html#" + tile(event).id; });
}

// ---- ranked bars grow in when they come into view
for (const list of document.querySelectorAll(".bars")) {
  if (calm) continue;
  list.classList.add("wait");
  near(list, () => requestAnimationFrame(() => list.classList.remove("wait")), "-60px 0px");
  setTimeout(() => list.classList.remove("wait"), 6000);          // never left hidden where frames are not being drawn
}

// ---- the rendered robot wiped over its collision bodies
for (const view of document.querySelectorAll(".wipe-view")) {
  const input = view.querySelector("input"), rest = Number(input.value);
  const place = value => view.style.setProperty("--x", value + "%");
  let touched = false;
  input.addEventListener("input", () => { touched = true; place(input.value); });
  if (calm) { place(rest); continue; }
  // Shown whole as rendered, then the handle slides in to its place on the robot.
  place(100);
  near(view, () => {
    const start = performance.now() + 500, span = 1300;
    const slide = now => {
      if (touched) return;
      const t = Math.min(1, Math.max(0, (now - start) / span)), eased = 1 - Math.pow(1 - t, 3);
      place(100 - (100 - rest) * eased);
      if (t < 1) requestAnimationFrame(slide);
    };
    requestAnimationFrame(slide);
    setTimeout(() => { if (!touched) place(rest); }, 2600);      // also where frames are not being drawn
  }, "-120px 0px");
}

// ---- results: columns per tier drawn from the tables, which stay below as the numbers
const tablesBox = document.getElementById("result-tables"), chartBox = document.getElementById("ubs-chart");
if (tablesBox && chartBox && document.createElementNS) {
  const NS = "http://www.w3.org/2000/svg";
  const draw = (name, attrs, text) => { const node = document.createElementNS(NS, name); for (const key in attrs) node.setAttribute(key, attrs[key]); if (text !== undefined) node.textContent = text; return node; };
  const names = {ours: "Dual world model (ours)", ref: "Reference stack", oracle: "Privileged oracle"}, ink = {ours: "#2f63c0", ref: "#898781", oracle: "#2e2d29"};
  const slots = ["Tier 0", "Tier 1", "Tier 2", "Tier 3", "All tiers"];
  const W = 520, H = 318, left = 32, top = 18, bottom = 32, plot = H - top - bottom, slotW = (W - left - 6 - 22) / 5;
  const y = value => top + plot * (1 - value / 100);
  const column = (x, value, kind) => {
    const h = Math.max(plot * value / 100, 1.2), r = Math.min(4, h), y0 = top + plot - h;
    return draw("path", {class: "bar " + kind, d: "M" + x + " " + (top + plot) + "V" + (y0 + r) + "a" + r + " " + r + " 0 0 1 " + r + " " + (-r) + "h" + (22 - 2 * r) + "a" + r + " " + r + " 0 0 1 " + r + " " + r + "V" + (top + plot) + "Z"});
  };
  const pair = chartBox.querySelector(".chart-pair");
  tablesBox.querySelectorAll("table").forEach(table => {
    const data = {};
    for (const row of table.tBodies[0].rows) data[row.dataset.sys] = Array.from(row.cells).slice(1, 6).map(cell => parseFloat(cell.textContent));
    const [title, ...rest] = table.caption.textContent.split(" · ");
    const panel = document.createElement("div"), heading = document.createElement("h3"), small = document.createElement("small"), tip = document.createElement("div");
    panel.className = "chart-panel"; heading.textContent = title; small.textContent = "UBS · " + rest.join(" · "); heading.append(small);
    tip.className = "chart-tip"; tip.hidden = true;
    const svg = draw("svg", {viewBox: "0 0 " + W + " " + H, role: "group", "aria-label": title + ": UBS per tier and over all tiers. The numbers follow below the chart."});
    const grid = draw("g", {class: "grid"});
    for (const value of [0, 25, 50, 75, 100]) {
      grid.append(draw("line", {x1: left, x2: W - 6, y1: y(value), y2: y(value), class: value ? "" : "base"}), draw("text", {x: left - 6, y: y(value) + 4, "text-anchor": "end"}, String(value)));
    }
    svg.append(grid);
    slots.forEach((label, k) => {
      const x0 = left + slotW * k + (k === 4 ? 22 : 0), cx = x0 + slotW / 2, values = {ours: data.ours[k], ref: data.ref[k], oracle: data.oracle[k]};
      const group = draw("g", {class: "slot", tabindex: "0", role: "img", "aria-label": label + ": " + ["ours", "ref", "oracle"].map(s => names[s] + " " + values[s].toFixed(1)).join(", ")});
      group.append(draw("rect", {class: "hit", x: x0 + 3, y: top - 8, width: slotW - 6, height: plot + 8, rx: 3}),
        draw("rect", {class: "reach", x: cx - 29, y: y(values.oracle), width: 58, height: plot * values.oracle / 100}),
        column(cx - 23, values.ref, "ref"), column(cx + 1, values.ours, "ours"),
        draw("line", {class: "tick", x1: cx - 29, x2: cx + 29, y1: y(values.oracle), y2: y(values.oracle)}),
        draw("text", {class: "val", x: cx + 12, y: Math.min(y(values.ours), values.oracle - values.ours < 9 ? y(values.oracle) : Infinity) - 6, "text-anchor": "middle"}, values.ours.toFixed(1)),
        draw("text", {class: "xlab", x: cx, y: H - 10, "text-anchor": "middle"}, label));
      for (const bar of group.querySelectorAll(".bar")) bar.style.transitionDelay = (90 * k) + "ms";
      const show = () => {
        tip.replaceChildren(Object.assign(document.createElement("div"), {className: "t", textContent: label}));
        for (const s of ["ours", "ref", "oracle"]) {
          const line = document.createElement("div"), key = document.createElement("i"), value = document.createElement("b");
          key.style.background = ink[s]; value.textContent = values[s].toFixed(1); line.append(key, names[s], value); tip.append(line);
        }
        tip.hidden = false;
        const box = svg.getBoundingClientRect(), scale = box.width / W, wide = tip.offsetWidth, x = cx * scale;
        tip.style.left = Math.max(0, Math.min(box.width - wide, x > box.width / 2 ? x - wide - 34 * scale : x + 34 * scale)) + "px";
        tip.style.top = (svg.offsetTop + 12 * scale) + "px";
      };
      const hide = () => { tip.hidden = true; };
      group.addEventListener("pointerenter", show); group.addEventListener("pointerleave", hide);
      group.addEventListener("focus", show); group.addEventListener("blur", hide);
      svg.append(group);
    });
    svg.insertBefore(draw("line", {x1: left + slotW * 4 + 11, x2: left + slotW * 4 + 11, y1: top, y2: top + plot, stroke: "#e6e5df"}), svg.querySelector(".slot"));
    panel.append(heading, svg, tip); pair.append(panel);
    if (calm) svg.classList.add("in"); else near(svg, () => requestAnimationFrame(() => svg.classList.add("in")), "-80px 0px");
  });
  const numbers = document.createElement("details"), summary = document.createElement("summary");
  numbers.className = "numbers"; summary.textContent = "Numbers (with eCPH)";
  tablesBox.before(numbers); numbers.append(summary, tablesBox);
  chartBox.hidden = false;
}
