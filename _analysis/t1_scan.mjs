
// t1_scan.mjs — honest peripheral-base access census.
// Fixes: (b) stops at base-register clobber / control transfer; (a) also considers MOVW+MOVT pairs.
import fs from "node:fs";
const a = process.argv.slice(2);
const file=a[0]; const gi=(n,d)=>{const i=a.indexOf(n);return i>=0?parseInt(a[i+1],16):d;};
const BASE=gi("--base",0x02000000), LO=gi("--lo",0x10000000), WIN=gi("--win",40);
const b=fs.readFileSync(file); const W=b.length>>2; const rd=(i)=>b.readUInt32LE(i*4);
const hex=(n,w=8)=>"0x"+(n>>>0).toString(16).padStart(w,"0");
const R=(n)=>(n===13?"sp":n===14?"lr":n===15?"pc":"r"+n);

function writes(w){const out=new Set();const cond=w>>>28;if(cond===0xF)return out;const cls=(w>>>26)&3;
 if(cls===0){const opc=(w>>>21)&15;if(!(opc>=8&&opc<=11))out.add((w>>>12)&15);}
 else if(cls===1){const L=(w>>>20)&1;if(L||((w>>>24)&1))out.add((w>>>12)&15);}   // loads & pre/post-indexed stores
 else if(cls===2&&(w&0x02000000)===0){const L=(w>>>20)&1;if(L)for(let i=0;i<16;i++)if((w&0xFFFF)&(1<<i))out.add(i);}
 if(((w&0x0FF00000)===0x03000000)||((w&0x0FF00000)===0x03400000))out.add((w>>>12)&15);
 if((w&0x0E000090)===0x00000090&&((w>>>25)&7)!==0&&((w>>>20)&1))out.add((w>>>12)&15);
 if((w&0x0FFFFFF0)===0x012FFF10){} // bx: no write
 return out;}
function memop(w){ // -> {rn, off, L, width} for [rn,#imm] immediate forms only
 const cls=(w>>>26)&3;
 if(cls===1){const I=(w>>>25)&1;if(I)return null;const P=(w>>>24)&1,U=(w>>>23)&1,B=(w>>>22)&1,L=(w>>>20)&1;
  const rn=(w>>>16)&15;if(rn===15)return null;
  const imm=w&0xFFF;if(!P)return {rn,off:(U?imm:-imm),L,width:B?8:32,pre:false};
  return {rn,off:(U?imm:-imm),L,width:B?8:32,pre:true};}
 if((w&0x0E000090)===0x00000090&&((w>>>25)&7)!==0){const P=(w>>>24)&1,U=(w>>>23)&1,I=(w>>>22)&1,L=(w>>>20)&1;
  const rn=(w>>>16)&15;if(rn===15||I||!P)return null;const imm=(((w>>>8)&15)<<4)|(w&15);
  return {rn,off:(U?imm:-imm),L,width:((w>>>5)&3)===1?16:32,pre:true};}
 return null;}
function term(w){const cond=w>>>28;
 if((w&0x0FFFFFF0)===0x012FFF10)return true;
 if(cond===0xF)return true;
 if(((w>>>25)&7)===5)return true;
 if(((w>>>27)&1)===1&&((w>>>25)&1)===0&&((w>>>24)&1)===1&&((w>>>20)&1)===1&&((w>>>16)&15)===15)return true;
 if(((w>>>26)&3)===2&&(w&0x02000000)===0&&((w>>>20)&1)&&(w&0x8000))return true;
 return false;}

// pass 1: literal loads
const cands=[];
for(let i=0;i<W;i++){const ins=rd(i);
 if((ins&0x0F7F0000)!==0x051F0000&&(ins&0x0F7F0000)!==0x059F0000)continue;
 const U=(ins>>>23)&1,imm=ins&0xFFF;const la=((BASE+i*4+8+(U?imm:-imm))>>>0);
 const idx=(la-BASE)>>>2; if(la<BASE||idx>=W)continue;
 const v=rd(idx)>>>0; if(v<LO)continue;
 cands.push({i,reg:(ins>>>12)&15,val:v,src:"lit"});}
// pass 2: movw/movt
for(let i=1;i<W;i++){const ins=rd(i);
 if((ins&0x0FF00000)!==0x03400000)continue; // movt
 const rg=(ins>>>12)&15, hi=((((ins>>>16)&0xF)<<12)|(ins&0xFFF));
 for(let k=Math.max(0,i-3);k<i;k++){const w2=rd(k);
  if((w2&0x0FF00000)===0x03000000&&((w2>>>12)&15)===rg){const lo=((((w2>>>16)&0xF)<<12)|(w2&0xFFF));
   const v=(((hi<<16)|lo)>>>0); if(v>=LO)cands.push({i,reg:rg,val:v,src:"movwt"});break;}
  if(writes(w2).has(rg))break;}}

const agg=new Map();
for(const c of cands){
 const acc=[];let cur=c.reg,clob=false;
 for(let k=c.i+1;k<Math.min(c.i+WIN,W);k++){
  const w2=rd(k);
  const m=memop(w2);
  if(m&&m.rn===cur)acc.push({k,off:m.off,L:m.L,width:m.width});
  if(term(w2))break;
  const wr=writes(w2);
  if(wr.has(cur)){break;}
 }
 if(!acc.length)continue;
 const key=hex(c.val);
 let e=agg.get(key); if(!e){e={val:c.val,sites:[],offs:new Map()};agg.set(key,e);}
 e.sites.push({at:BASE+c.i*4,reg:R(c.reg),src:c.src,n:acc.length});
 for(const x of acc){const kk=(x.L?"R":"W")+x.width+":"+hex(((x.off%0x100000)+0x100000)%0x100000,3);
  e.offs.set(kk,(e.offs.get(kk)||0)+1);}
}
const rows=[...agg.values()].sort((x,y)=>y.sites.length-x.sites.length);
console.log("bases with >=1 real [base+off] access inside the same basic block: "+rows.length);
for(const e of rows.slice(0,26)){
 const of=[...e.offs.entries()].sort((p,q)=>q[1]-p[1]).slice(0,10).map(([k,v])=>k+" x"+v).join("  ");
 console.log("\n"+hex(e.val)+"  sites="+e.sites.length+"  ["+e.sites.slice(0,6).map(s=>hex(s.at)+"/"+s.reg+"/"+s.src).join(" ")+(e.sites.length>6?" ...":"")+"]");
 console.log("   "+of);
}
