import fs from "node:fs";
import { dec } from "./r3_arm.mjs";
const BASE=0x02000000, b=fs.readFileSync("_research/k3ii_decoded.bin");
const w32=(a)=>b.readUInt32LE((a-BASE)>>>0);
const hex=(n,k=8)=>"0x"+(n>>>0).toString(16).padStart(k,"0");
const inWin=(a)=>(a>=0x20050000&&a<0x2005B000)||(a>=0x20060000&&a<0x2006B000);
function analyze(lo,hi,label){
  console.log("\n#### "+label);
  const reg={}; const v={}; const loops=[]; const out=[];
  for(let a=lo;a<hi;a+=4){
    const d=dec(a);
    if(d.kind==="bcc"&&d.tgt!==undefined&&d.tgt<a&&d.tgt>=lo&&a-d.tgt<=0x100) loops.push([d.tgt,a]);
    if(d.kind==="mem"&&d.Rn===15&&d.L&&d.imm!==undefined){ const lit=(a+8+d.imm)>>>0; reg[d.Rd]=w32(lit); v[d.Rd]=w32(lit); }
    else if(d.kind==="mem"&&d.P&&d.imm!==undefined&&reg[d.Rn]!==undefined){
      const abs=(reg[d.Rn]+d.imm)>>>0;
      if(inWin(abs)) out.push(hex(a)+" "+(d.L?"R":"W")+" "+hex(abs)+" off="+hex(abs-(abs<0x20060000?0x20050000:0x20060000),4)+(d.L?"":" <= "+hex(v[d.Rd]))+"  "+d.ins);
    }
    if(d.kind==="dp"&&d.op===13&&d.imm!==null) v[d.Rd]=d.imm;
    else if(d.kind==="dp"&&d.Rd!==undefined&&typeof d.Rd==="number"&&!(d.kind==="mem")) v[d.Rd]=undefined;
  }
  console.log("  访问条数 "+out.length);
  for(const s of out) console.log("   "+s);
  console.log("  循环 "+loops.length+"：");
  for(const [h,t] of loops) console.log("   "+hex(h)+".."+hex(t)+" body="+((t-h)/4+1)+" : "+[...Array((t-h)/4+1)].map((_,k)=>dec(h+k*4).text).join(" ; "));
}
analyze(0x02020800,0x02021100,"copy A @0x02020xxx");
analyze(0x022e7100,0x022e7800,"copy B @0x022e7xxx");
analyze(0x02150f00,0x02151300,"copy C @0x02151xxx");
console.log("\n-- 可疑指令原始字 --");
for(const a of [0x022e7210,0x022e721c,0x022e7228,0x022e7234,0x02020b0c,0x02020b10]) console.log("  "+hex(a)+" "+hex(w32(a)));
