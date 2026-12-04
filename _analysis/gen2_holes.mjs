
import fs from "node:fs";
const isP = c => c >= 0x20 && c <= 0x7e;
const F = { k1II:"_research/k1II_ext/k1II_v251_fwdc240b.bin", k3III:"_research/k3III_ext/k3III_v220_fwdc233b.bin" };
function hits(buf,pat,maxHole){ const L=pat.length,n=buf.length,out=[];
  for(let o=0;o+L<=n;o++){ if(buf[o]!==pat.charCodeAt(0))continue;
    let k=0,q=0,h=0,holePos=[]; let ok=false;
    while(k<L){ const c=buf[o+q];
      if(c===pat.charCodeAt(k)){k++;q++;}
      else if(h<maxHole&&!isP(c)){holePos.push(q);h++;q++;}
      else break; }
    if(k===L) out.push({o,holePos,holeBytes:[...buf.subarray(o+holePos[0],o+q)].slice(0,4)}); }
  return out; }
for (const [k,p] of Object.entries(F)) {
  const b=fs.readFileSync(p);
  console.log("=== "+k);
  for (const kw of ["Copyright","opyrigh"]) {
    for (const h of hits(b,kw,2).slice(0,6)) {
      const a=Math.max(0,h.o-24), z=h.o+kw.length+24;
      let t=""; for(let i=a;i<z;i++){const c=b[i]; t+= isP(c)?String.fromCharCode(c): (c===0?"\\0":"<"+c.toString(16).padStart(2,"0")+">");}
      console.log("  "+kw+" @0x"+h.o.toString(16)+" holePos="+JSON.stringify(h.holePos)+" holeBytes="+JSON.stringify(h.holeBytes)+"  ["+t+"]");
    }
  }
}
