// No keys, labels, counts or reference order. Array indices are the only names.
const CalendarOrder = (() => {
  "use strict";
  const tolerance = 1e-12;
  function center(matrix) {
    const n = matrix.length;
    if (!Number.isInteger(n) || n < 2 || n > 11 ||
        !matrix.every(row => Array.isArray(row) && row.length === n)) {
      throw Error("Use a square table with 2 to 11 rows.");
    }
    return matrix.map((row,i) => {
      let sum = 0;
      for (let j = 0; j < n; j++) {
        if (i === j) continue;
        const v = row[j];
        if (!Number.isFinite(v) || v < 0 || v > 1)
          throw Error("Enter a rate from 0 to 1 in row " + (i+1) + ", column " + (j+1) + ".");
        sum += v;
      }
      return row.map((v,j) => i === j ? 0 : v - sum/(n-1));
    });
  }

  function parse(input) {
    const text = input.trim().replace(/^\uFEFF/, "");
    if (text.length > 12000) throw Error("This table is too long. Use up to 11 tasks.");
    const cells = text.split(/\r?\n/).map(row => row.split(","));
    const result = cells.map((row,i) => row.map((cell,j) => {
      if (i === j) return null;
      const v = cell.trim();
      return /^(\d+(\.\d*)?|\.\d+)(e[+-]?\d+)?$/i.test(v) ? Number(v) : NaN;
    }));
    center(result);
    return result;
  }

  // For a row i placed q slots from the next available slot:
  // the known prefix contributes bonus[i] * decay^q. Its q unfilled
  // predecessors can score at most the q largest remaining entries
  // of row i, largest nearest. Allow each row to choose independently,
  // except that one row must go next. This overestimates the best suffix.
  function prepare(x,decay) {
    const n=x.length, size=1<<n;
    const indices=new Uint8Array(size);
    const factors=Float64Array.from({length:n},(_,j)=>decay**j);
    for(let j=0;j<n;j++) indices[1<<j]=j;
    const counts=new Uint8Array(size);
    const upper=new Float64Array(size*n*n);
    for(let mask=1;mask<size;mask++){
      const avail=[];
      for(let i=0;i<n;i++) if(mask&(1<<i)) avail.push(i);
      counts[mask]=avail.length;
      for(const i of avail){
        const row=[];
        for(const k of avail) if(k!==i) row.push(x[i][k]);
        row.sort((a,b)=>b-a);
        const start=(mask*n+i)*n;
        for(let q=1;q<=row.length;q++){
          upper[start+q]=upper[start+q-1]+factors[q-1]*row[q-1];
        }
      }
    }
    return {indices,factors,counts,upper};
  }

  function solver(matrix,decay=0.5) {
    const x=center(matrix), n=x.length;
    if(!Number.isFinite(decay) || decay<0 || decay>1) throw Error("Invalid decay.");
    const {indices,factors,counts,upper}=prepare(x,decay);
    const path=new Uint8Array(n);
    const bonus=Array.from({length:n},()=>new Float64Array(n));
    const links=Array.from({length:n},()=>new Uint16Array(n));
    const best={order:[],score:-Infinity,tied:false};
    const alternatives=Array.from({length:n-1},()=>({order:[],score:-Infinity}));
    let visited=0;

    function bound(mask,b){
      const length=counts[mask];
      let sum=0, penalty=Infinity;
      for(let m=mask;m;m&=m-1){
        const i=indices[m&-m];
        const start=(mask*n+i)*n;
        let high=b[i];
        for(let q=1;q<length;q++) high=Math.max(high,upper[start+q]+factors[q]*b[i]);
        sum+=high;
        penalty=Math.min(penalty,high-b[i]);
      }
      return sum-penalty;
    }

    // The first pass finds the maximum. On the second pass, "lost"
    // is a bit set of winning adjacencies absent from the prefix.
    function visit(mask,depth,total,lost){
      const b=bonus[depth], second=lost!==-1;
      if(!lost) return;
      if(mask & (mask-1)){
        let cutoff=best.score;
        if(second){
          cutoff=Infinity;
          for(let r=lost;r;r&=r-1) cutoff=Math.min(cutoff,alternatives[indices[r&-r]].score);
        }
        if(cutoff>-Infinity){
          const high=total+bound(mask,b);
          // Lexicographic traversal already has the earliest tied winner.
          if(high<cutoff-tolerance || ((second || best.tied) && high<=cutoff+tolerance/2)) return;
        }
      }
      for(let todo=mask;todo;todo&=todo-1){
        const bit=todo&-todo, cur=indices[bit], left=mask^bit;
        const next=depth && second ? lost&~links[path[depth-1]][cur] : lost;
        if(!next) continue;
        const score=total+b[cur];
        path[depth]=cur;
        if(!left){
          visited++;
          if(!second){
            if(score>best.score+tolerance) {
              best.order=Array.from(path);
              best.score=score;
              best.tied=false;
            }else if(Math.abs(score-best.score)<=tolerance) best.tied=true;
          }else{
            for(let r=next;r;r&=r-1){
              const other=alternatives[indices[r&-r]];
              if(score>other.score+tolerance) {
                other.order=Array.from(path);
                other.score=score;
              }
            }
          }
        }else{
          const v=bonus[depth+1];
          for(let r=left;r;r&=r-1){
            const k=indices[r&-r];
            v[k]=x[k][cur]+decay*b[k];
          }
          visit(left,depth+1,score,next);
        }
      }
    }
    visit((1<<n)-1,0,0,-1);
    for(let j=0;j<n-1;j++) links[best.order[j]][best.order[j+1]]=1<<j;
    visit((1<<n)-1,0,0,(1<<(n-1))-1);
    for(const a of alternatives) a.margin=Math.max(0,best.score-a.score);
    return {...best,alternatives,visited};
  }

  function score(matrix,p,decay=0.5) {
    const x=center(matrix);
    if(p.length!==x.length || new Set(p).size!==x.length ||
       !p.every(i=>Number.isInteger(i) && i>=0 && i<x.length)) throw Error("Expected a permutation.");
    let out=0;
    for(let i=1;i<p.length;i++) {
      for(let j=0;j<i;j++) out+=x[p[i]][p[j]]*decay**(i-j-1);
    }
    return out;
  }
  return {center,parse,solve:solver,score};
})();

if(typeof module!=="undefined") module.exports=CalendarOrder;
