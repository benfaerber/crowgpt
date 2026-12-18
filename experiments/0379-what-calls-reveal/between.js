"use strict";
(() => {
  const {$,el,buttons,assert}=noteTools();
  const cases=JSON.parse($("evidence").textContent).between;
  const full=$("bt-audio"),clip=$("bt-slice");
  let row,wide=false,segment=-1,frame=null;
  function speed(){
    for(const sound of [full,clip]){
      sound.defaultPlaybackRate=Number($("bt-speed").value);
      sound.playbackRate=sound.defaultPlaybackRate;
    }
  }
  function play(sound) {
    speed();
    sound.play().catch(e=>{
      if(e.name!=="AbortError")$("bt-count").textContent="Audio unavailable. Use a browser with WAV support.";
    });
  }
  function update(){
    let t=full.currentTime;
    if(segment>=0)t=row.segments[segment][0]+clip.currentTime;
    $("bt-head").style.left=Math.min(100,t*100/row.length)+"%";
    const active=row.segments.findIndex(([a,b])=>a<=t+.0001&&b>t);
    for(const node of $("bt-list").children)node.classList.toggle("now",Number(node.value)===active);
  }
  function loop(){
    cancelAnimationFrame(frame);
    update();
    if(!clip.paused||!full.paused)frame=requestAnimationFrame(loop);
  }
  function stopClip(){
    clip.pause();
    segment=-1;
  }
  function listen(i){
    full.pause();
    clip.pause();
    segment=i;
    clip.src=row.clips[i];
    play(clip);
  }
  function draw(){
    $("bt-list").replaceChildren();
    $("bt-marks").replaceChildren();
    $("bt-legend").replaceChildren();
    const mode=$("bt-which").value;
    const included=row.segments.map((_,i)=>i).filter(i=>wide||row.selected[i]);
    const n=included.length;
    const right=included.filter(i=>row.rank[mode][i]===1).length;
    const other=included.filter(i=>row.labels[i]).length;
    for (const [i,name] of row.names.entries()){
      if(!wide&&i)continue;
      $("bt-legend").append(el("span",name+(i?" · partner":" · female"),i?"partner":""));
    }
    for (const i of included){
      const [a,b]=row.segments[i],otherBird=row.labels[i];
      const bar=el("span",undefined,otherBird?"partner":"");
      bar.style.left=(a*100/row.length)+"%";
      bar.style.width=((b-a)*100/row.length)+"%";
      $("bt-marks").append(bar);
      const button=el("button");
      button.value=i;
      button.className=otherBird?"partner":"";
      button.append(el("b",row.names[otherBird]),el("span",Math.round(1000*(b-a))+" ms"),el("span","Rank "+row.rank[mode][i]));
      button.onclick=()=>listen(i);
      const pos=(a-row.segments[0][0]).toFixed(2);
      button.setAttribute("aria-label","Replay "+row.names[otherBird]+" at "+pos+" seconds from first mark, "+button.children[1].textContent+", rank "+row.rank[mode][i]+" of "+row.n);
      $("bt-list").append(button);
    }
    $("bt-count").textContent=wide?
      "The survey includes "+(n-other)+" calls by "+row.names[0]+" and "+other+" shorter calls by "+row.names[1]+".":
      "All "+n+" selected calls belong to "+row.names[0]+". Listen between them, then switch to the broader survey.";
    $("bt-model").textContent="Given all "+row.n+" names in this colony, the model put the marked caller first on "+right+" of "+n+" calls shown. "+
      (mode==="broad"?"Training includes nearby calls on other dates.":"Training calls were at least one second from other marks, on other dates.");
    update();
  }
  for(const audio of [full,clip]){
    audio.addEventListener("play",()=>{
      if(audio===full)stopClip();
      for (const other of document.querySelectorAll("audio"))if(other!==audio)other.pause();
      loop();
    });
    for (const event of ["seeked","pause","ended"]) audio.addEventListener(event,update);
  }
  clip.addEventListener("ended",()=>{
    if(segment>=0)full.currentTime=row.segments[segment][1];
    segment=-1;
    update();
  });
  $("bt-start").onclick=()=>{stopClip();full.currentTime=0;play(full);};
  $("bt-which").onchange=draw;
  $("bt-speed").onchange=speed;
  buttons("bt-case",k=>{
    full.pause();
    stopClip();
    row=cases[k];
    full.src=row.audio;
    $("bt-picture").src=row.image;
    $("bt-picture").alt="Spectrogram of "+row.length.toFixed(2)+" seconds in colony "+(k?"B":"A")+". The recording stays fixed when the labels change.";
    draw();
  });
  buttons("bt-layer",i=>{wide=Boolean(i);draw();});
  assert(cases.map(q=>q.labels.length).join(",")==="5,9","Two complete passages");
})();
