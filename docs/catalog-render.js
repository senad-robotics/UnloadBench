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
  function draw(container, scene, solids, mode) {
    // Camera is on the open (-X) end of the carrier and looks down towards the load.
    const top = mode==="top";
    const horizontal = top ? [1,0,0] : [.8660254,-.5,0];
    const up = top ? [0,1,0] : [.275,.476314,.835165];
    const camera = top ? [0,0,1] : [-.41758,-.72327,.55];
    const dot = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
    const project = p=>[dot(p,horizontal),-dot(p,up),dot(p,camera)];
    const length=scene.length*1000, halfWidth=scene.width*500;
    const deck=[[0,-halfWidth,0],[length,-halfWidth,0],[length,halfWidth,0],[0,halfWidth,0]].map(project);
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
    const xs=all.map(p=>p[0]), ys=all.map(p=>p[1]);
    const [x0,x1,y0,y1]=[Math.min(...xs),Math.max(...xs),Math.min(...ys),Math.max(...ys)];
    const width=800,height=365,scale=Math.min((width-54)/(x1-x0),(height-48)/(y1-y0));
    const pixel=([x,y])=>[width/2+(x-(x0+x1)/2)*scale,height/2+(y-(y0+y1)/2)*scale];
    const poly=points=>points.map(p=>pixel(p).map(v=>v.toFixed(2)).join(",")).join(" ");
    const svg=elem("svg",{viewBox:"0 0 800 365","aria-hidden":"true","focusable":"false"});
    const group=elem("g",{"stroke-linejoin":"round","stroke-width":.68,stroke:"#614e43"});
    svg.append(elem("polygon",{points:poly(deck),fill:"#31425a",stroke:"#95a9bd","stroke-width":1.4}));
    for (const face of faces.sort((a,b)=>a.depth-b.depth)) {
      group.append(elem("polygon",{points:poly(face.points),fill:face.color}));
    }
    svg.append(group);
    container.replaceChildren(svg);
  }
  return {body,draw};
})();
