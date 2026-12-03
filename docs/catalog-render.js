// Orthographic geometry preview of the published carrier deck and oriented cargo.
"use strict";

const catalogDrawing = (() => {
  const ns = "http://www.w3.org/2000/svg";
  const box = {
    vertices: [[-1,-1,-1], [1,-1,-1], [1,1,-1], [-1,1,-1], [-1,-1,1], [1,-1,1], [1,1,1], [-1,1,1]],
    faces: [[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]
  };
  const tube = {vertices: [], faces: []};
  const segments = 20;
  for (const z of [-1,1]) {
    for (let i = 0; i < segments; i++) {
      const angle = i * Math.PI * 2 / segments;
      tube.vertices.push([Math.cos(angle),Math.sin(angle),z]);
    }
  }
  for (let i = 0; i < segments; i++) {
    const next = (i+1)%segments;
    tube.faces.push([i,next,next+segments,i+segments]);
  }
  const rim = Array.from({length:segments},(_,i)=>i);
  tube.faces.push([...rim].reverse(),rim.map(i=>i+segments));

  function body(row) {
    const [cx,cy,cz,dx,dy,dz] = row;
    const qLength = Math.hypot(...row.slice(6,10));
    const [w,x,y,z] = row.slice(6,10).map(n=>n/qLength);
    const mesh = row[10] ? tube : box;
    const vertices = mesh.vertices.map(([a,b,c])=>{
      a *= dx/2; b *= dy/2; c *= dz/2;
      return [
        cx + a*(1-2*(y*y+z*z)) + b*2*(x*y-z*w) + c*2*(x*z+y*w),
        cy + a*2*(x*y+z*w) + b*(1-2*(x*x+z*z)) + c*2*(y*z-x*w),
        cz + a*2*(x*z-y*w) + b*2*(y*z+x*w) + c*(1-2*(x*x+y*y))
      ];
    });
    return {vertices, faces:mesh.faces, height:Math.max(...vertices.map(p=>p[2]))};
  }
  function elem(name, attrs={}) {
    const node = document.createElementNS(ns,name);
    for (const [key,value] of Object.entries(attrs)) node.setAttribute(key,value);
    return node;
  }
  function cargoColor(fraction, light) {
    const low = [169,117,71], high = [248,207,151];
    return "rgb("+low.map((x,i)=>Math.round((x+(high[i]-x)*fraction)*light)).join(",")+")";
  }
  // The default view stands on the open (-X) end of the carrier and looks down towards the load.
  const defaultView = {yaw:-30, elev:33.367};
  // The picture as plain geometry: the deck and the visible faces from back to front, in pixels of a width x height frame.
  function layout(scene, solids, mode, view) {
    const top = mode==="top";
    const yaw = ((view && Number.isFinite(view.yaw)) ? view.yaw : defaultView.yaw) * Math.PI/180;
    const elev = Math.min(85,Math.max(8,(view && Number.isFinite(view.elev)) ? view.elev : defaultView.elev)) * Math.PI/180;
    const [cy,sy,ce,se] = [Math.cos(yaw),Math.sin(yaw),Math.cos(elev),Math.sin(elev)];
    const horizontal = top ? [1,0,0] : [cy,sy,0];
    const up = top ? [0,1,0] : [-sy*se,cy*se,ce];
    const camera = top ? [0,0,1] : [sy*ce,-cy*ce,se];
    const dot = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
    const project = p=>[dot(p,horizontal),-dot(p,up),dot(p,camera)];
    const length=scene.length*1000, halfWidth=scene.width*500;
    let near=0, far=length;
    if (view && view.fit && solids.length) {
      // The deck drawn around the load alone: a long carrier leaves most of its floor empty behind the first rows.
      let lo=Infinity, hi=-Infinity;
      for (const solid of solids) for (const p of solid.vertices) { if (p[0]<lo) lo=p[0]; if (p[0]>hi) hi=p[0]; }
      near=Math.max(0,Math.min(lo-350,0)); far=Math.min(length,hi+350);
    }
    const deck=[[near,-halfWidth,0],[far,-halfWidth,0],[far,halfWidth,0],[near,halfWidth,0]].map(project);
    const all = deck.slice(), faces=[];
    const highest=solids.reduce((peak,s)=>Math.max(peak,s.height),1);
    for (const solid of solids) {
      const points=solid.vertices.map(project);
      all.push(...points);
      for (const face of solid.faces) {
        const p=face.map(i=>points[i]), a=p[0], b=p[1], c=p[2];
        const area=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
        if (area>=-0.00001) continue;
        const va=solid.vertices[face[0]], vb=solid.vertices[face[1]], vc=solid.vertices[face[2]];
        const u=vb.map((v,i)=>v-va[i]), v=vc.map((q,i)=>q-va[i]);
        const normal=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
        const light=top ? 1 : .78+.25*dot(normal,[-.39,.2,.898])/Math.hypot(...normal);
        faces.push({points:p, depth:p.reduce((v,p)=>v+p[2],0)/p.length, color:cargoColor(Math.max(0,solid.height/highest),light)});
      }
    }
    let x0=Infinity, x1=-Infinity, y0=Infinity, y1=-Infinity;
    for (const p of all) { if (p[0]<x0) x0=p[0]; if (p[0]>x1) x1=p[0]; if (p[1]<y0) y0=p[1]; if (p[1]>y1) y1=p[1]; }
    const width=(view && view.width) || 800, height=(view && view.height) || 365, pad=(view && view.pad!==undefined) ? view.pad : 27;
    const scale=Math.min((width-2*pad)/(x1-x0),(height-2*pad+6)/(y1-y0));
    const pixel=([x,y])=>[width/2+(x-(x0+x1)/2)*scale,height/2+(y-(y0+y1)/2)*scale];
    faces.sort((a,b)=>a.depth-b.depth);
    return {width, height, deck:deck.map(pixel), faces:faces.map(face=>({color:face.color, points:face.points.map(pixel)}))};
  }
  function draw(container, scene, solids, mode, view) {
    const picture=layout(scene,solids,mode,view);
    const poly=points=>points.map(p=>p.map(v=>v.toFixed(2)).join(",")).join(" ");
    const svg=elem("svg",{viewBox:"0 0 "+picture.width+" "+picture.height,"aria-hidden":"true","focusable":"false"});
    const group=elem("g",{"stroke-linejoin":"round","stroke-width":(view && view.stroke) || .68,stroke:(view && view.edge) || "#614e43"});
    svg.append(elem("polygon",{points:poly(picture.deck),fill:(view && view.deck) || "#31425a",stroke:(view && view.deckEdge) || "#95a9bd","stroke-width":1.4}));
    for (const face of picture.faces) group.append(elem("polygon",{points:poly(face.points),fill:face.color}));
    svg.append(group);
    container.replaceChildren(svg);
  }
  // The same picture on a canvas, for the many small previews of a list.
  function paint(canvas, scene, solids, mode, view) {
    const picture=layout(scene,solids,mode,view), ratio=Math.min(2,window.devicePixelRatio || 1);
    canvas.width=Math.round(picture.width*ratio); canvas.height=Math.round(picture.height*ratio);
    const g=canvas.getContext("2d");
    g.setTransform(ratio,0,0,ratio,0,0); g.clearRect(0,0,picture.width,picture.height); g.lineJoin="round";
    const trace=points=>{ g.beginPath(); points.forEach((p,i)=>i ? g.lineTo(p[0],p[1]) : g.moveTo(p[0],p[1])); g.closePath(); };
    trace(picture.deck); g.fillStyle=(view && view.deck) || "#31425a"; g.fill(); g.strokeStyle=(view && view.deckEdge) || "#95a9bd"; g.lineWidth=1; g.stroke();
    g.strokeStyle=(view && view.edge) || "#614e43"; g.lineWidth=(view && view.stroke) || .68;
    for (const face of picture.faces) { trace(face.points); g.fillStyle=face.color; g.fill(); g.stroke(); }
  }
  // Dragging turns the view about the vertical axis and tilts it; redraw(view) is called with the new angles.
  function orbit(target, view, redraw) {
    let start=null, frame=0;
    const paint=()=>{frame=0;redraw(view);};
    target.style.touchAction="pan-y"; target.style.cursor="grab";
    target.addEventListener("pointerdown",event=>{
      if (event.button!==undefined && event.button!==0) return;
      start={x:event.clientX,y:event.clientY,yaw:view.yaw,elev:view.elev};
      target.setPointerCapture?.(event.pointerId); target.style.cursor="grabbing";
    });
    target.addEventListener("pointermove",event=>{
      if (!start) return;
      view.yaw=start.yaw-(event.clientX-start.x)*.45;
      view.elev=Math.min(80,Math.max(10,start.elev+(event.clientY-start.y)*.3));
      if (!frame) frame=requestAnimationFrame(paint);
    });
    const end=()=>{start=null;target.style.cursor="grab";};
    target.addEventListener("pointerup",end); target.addEventListener("pointercancel",end);
    target.addEventListener("keydown",event=>{
      const step={ArrowLeft:[-8,0],ArrowRight:[8,0],ArrowUp:[0,4],ArrowDown:[0,-4]}[event.key];
      if (!step) return;
      event.preventDefault(); view.yaw+=step[0]; view.elev=Math.min(80,Math.max(10,view.elev+step[1])); redraw(view);
    });
  }
  return {body,draw,paint,orbit,defaultView};
})();
