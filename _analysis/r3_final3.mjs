import fs from "node:fs";
import { dec } from "./r3_arm.mjs";
const BASE=0x02000000, b=fs.readFileSync("_research/k3ii_decoded.bin");
const w32=(a)=>b.readUInt32LE((a-BASE)>>>0);
const hex=(n,k=8)=>"0x"+(n>>>0).toString(16).padStart(k,"0");
const inWin=(a)=>(a>=0x20050000&&a<0x2005B000)||(a>=0x20060000&&a<0x2006B000);
for (const [lo,hi,label] of [[0x02020a60,0x02021100,"A"],[0x022e7100,0x022e7840,"B"],[0x02151090,0x02151320,"C"]]) {
  console.log("\n#### copy "+label+" "+hex(lo)+".."+hex(hi));
  const reg={}, v={};
  for(let a=lo;a<hi;a+=4){
    const d=dec(a);
    if(d.kind==="mem"&&d.Rn===15&&d.L&&d.imm!==undefined){ const lit=(a+8+d.imm)>>>0; reg[d.Rd]=w32(lit); v[d.Rd]=w32(lit); continue; }
    if(d.kind==="movw"){ v[d.Rd]=d.imm; reg[d.Rd]=undefined; continue; }
    if(d.kind==="dp"&&d.op===13&&d.imm!==null){ v[d.Rd]=d.imm; reg[d.Rd]=undefined; continue; }
    if(d.kind==="mem"&&d.P&&d.imm!==undefined&&reg[d.Rn]!==undefined){
      const abs=(reg[d.Rn]+d.imm)>>>0;
      if(inWin(abs)){ console.log("  "+hex(a)+" "+(d.L?"R":"W")+" "+hex(abs)+" off="+hex(abs-(abs<0x20060000?0x20050000:0x20060000),4)+(d.L?"":" <= "+hex(v[d.Rd]))); continue; }
    }
    if(d.kind==="dp"||d.kind==="test"||d.kind==="mem"){ if(typeof d.Rd==="number"){ if(d.kind!=="test") v[d.Rd]=undefined; reg[d.Rd]=undefined; } }
  }
}
