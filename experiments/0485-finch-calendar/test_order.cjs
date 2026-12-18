const assert=require("node:assert/strict");
const calendar=require("./order.js");

function brute(m,decay){
  const rows=[];
  const x=calendar.center(m);
  function search(p,remaining){
    if(!remaining.length) {
      let value=0;
      p.forEach((t,i)=>{
        for(let j=0;j<i;j++) value+=x[t][p[j]]*decay**(i-j-1);
      });
      rows.push({order:p,score:value});
    }
    for(const k of remaining) search([...p,k],remaining.filter(v=>v!==k));
  }
  search([],m.map((_,i)=>i));
  const max=rows=>rows.reduce((a,b)=>a.score+1e-12<b.score ? b : a);
  const best=max(rows);
  const alternatives=best.order.slice(1).map((b,i)=>{
    const a=best.order[i];
    return max(rows.filter(r=>r.order.indexOf(a)+1!==r.order.indexOf(b)));
  });
  return {...best,alternatives,tied:rows.filter(r=>Math.abs(r.score-best.score)<=1e-12).length>1};
}

let state=485;
function random(){
  state=(Math.imul(state,1664525)+1013904223)>>>0;
  return state/2**32;
}

for(let n=2;n<=8;n++){
  for(const decay of [0,.5,.8,1]){
    for(const generate of [()=>0,()=>Math.round(random()),()=>Math.round(random()*5)/5,random]){
      const m=Array.from({length:n},()=>Array.from({length:n},()=>generate()));
      const a=calendar.solve(m,decay);
      const b=brute(m,decay);
      assert.deepEqual(a.order,b.order);
      assert.equal(a.tied,b.tied);
      assert.ok(Math.abs(a.score-b.score)<1e-11);
      a.alternatives.forEach((alt,i)=>{
        assert.deepEqual(alt.order,b.alternatives[i].order);
        assert.ok(Math.abs(alt.score-calendar.score(m,alt.order,decay))<1e-11);
      });
    }
  }
}
const demo=calendar.parse(",.1,.1\n.9,,.1\n.2,.9,");
assert.deepEqual(calendar.solve(demo).order,[0,1,2]);
assert.deepEqual(calendar.parse("ignored, 1\r\n1e-5,0"),[[null,1],[.00001,null]]);
for(const bad of ["",",0\n,5", "0,0\n0,0,5", "0,0\n1.001,0", "0,0\n-.2,0", "0,0\n0x0,0", ",5%\n.3,", "0,0\n∞,0"]){
  assert.throws(()=>calendar.parse(bad));
}
assert.throws(()=>calendar.solve(demo,-.1));
assert.throws(()=>calendar.score(demo,[1,1,2]));
assert.throws(()=>calendar.solve(Array.from({length:12},()=>Array(12).fill(0))));
console.log("Exact solutions, alternatives and ties agree with brute force for 112 matrices.");
