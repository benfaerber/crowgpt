"use strict";
function noteTools() {
  const $=id=>document.getElementById(id);
  const el=(tag,txt,cls)=>{
    const node=document.createElement(tag);
    if (txt!==undefined) node.textContent=txt;
    if (cls) node.className=cls;
    return node;
  };
  function tabulate(id,rows) {
    const body=$(id).tBodies[0];
    body.replaceChildren();
    for (const row of rows) {
      const tr=body.insertRow();
      for(const cell of row) tr.insertCell().textContent=cell;
    }
  }
  function buttons(id,handler) {
    const list=[...$(id).children];
    function show(i){
      list.forEach((b,j)=>b.setAttribute("aria-pressed",String(i===j)));
      handler(i);
    }
    list.forEach((b,i)=>b.onclick=()=>show(i));
    show(0);
  }
  const pct=(v,digits=1)=>(100*v).toFixed(digits)+"%";
  const delta=(v,digits=2)=>(v<0?"−":v>0?"+":"")+(Math.abs(v)*100).toFixed(digits);
  const fmt=n=>n.toLocaleString("en-US");
  const sum=a=>a.reduce((s,v)=>s+v,0);
  const mean=a=>sum(a)/a.length;
  const assert=(v,why)=>{if(!v) throw Error(why);};
  const color={a:"var(--mate)",b:"var(--miss)",ink:"var(--ink)",grid:"var(--line)"};

  function frame(id,top,range,xTicks,width=238) {
    const plane=$(id);
    const w=Math.max(230,plane.getBoundingClientRect().width),h=width;
    const x=v=>36+(w-56)*(v-range[0])/(range[1]-range[0]);
    const y=v=>h-31-(h-56)*v/top;
    plane.setAttribute("viewBox",[0,0,w,h].join(" "));
    plane.style.height=h+"px";
    plane.replaceChildren();
    function draw(tag,attrs,txt) {
      const elem=document.createElementNS("http://www.w3.org/2000/svg",tag);
      for (const [k,v] of Object.entries(attrs)) elem.setAttribute(k,v);
      if (txt!==undefined) elem.textContent=txt;
      plane.append(elem);
      return elem;
    }
    function label(a,b,value,fill="currentColor",align="middle") {
      draw("text",{x:a,y:b,"text-anchor":align,fill},value);
    }
    function rule(x1,y1,x2,y2,stroke=color.grid,size=1,dash="none") {
      return draw("line",{x1,y1,x2,y2,stroke,"stroke-width":size,"stroke-dasharray":dash});
    }
    function curve(data,series=0) {
      const points=data.map(([a,b])=>[x(a),y(b)].join(",")).join(" ");
      draw("polyline",{points,fill:"none",stroke:series?color.b:color.a,
        "stroke-linejoin":"round","stroke-width":2.5,"stroke-dasharray":series?"6 3":"none"});
    }
    function point(a,b,series=0) {
      if (series) draw("rect",{x:x(a)-4,y:y(b)-4,width:8,height:8,fill:color.b});
      else draw("circle",{cx:x(a),cy:y(b),r:4.5,fill:color.a});
    }
    for(let i=0;i<=4;i++){
      const v=i*top/4;
      rule(x(range[0]),y(v),x(range[1]),y(v));
      label(x(range[0])-5,y(v)+4,pct(v,0),"currentColor","end");
    }
    for (const [v,txt] of xTicks(w)) label(x(v),h-9,txt);
    return {draw,label,rule,curve,point,x,y,w,h};
  }
  return {$,el,tabulate,buttons,pct,delta,fmt,sum,mean,assert,color,frame};
}
