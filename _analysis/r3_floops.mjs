import { dec } from "./r3_arm.mjs";
import fs from "node:fs";
const BASE=0x02000000; const b=fs.readFileSync("_research/k3ii_decoded.bin");
const w32=(a)=>b.readUInt32LE((a-BASE)>>>0);
const hex=(n)=>"0x"+(n>>>0).toString(16).padStart(8,"0");
for (const [lo,hi,label] of [[0x02020800,0x02021300,"copy A (0x02020xxx)"],[0x022e7100,0x022e7900,"copy B (0x022e7xxx)"]]) {
  console.log("######## "+label);
  for(let a=lo;a<hi;a+=4){
    const d=dec(a);
    if(d.kind==="bcc"&&d.tgt!==undefined&&d.tgt<a&&a-d.tgt<=0x100){
      const head=d.tgt, n=(a-head)/4+1;
      // 循环体里找 ldr rX,[pc,#imm] 解析
      let detail=[];
      for(let x=head;x<=a;x+=4){ const e=dec(x); if(e.kind==="mem"&&e.Rn===15&&e.L){ const lit=(x+8+e.imm)>>>0; detail.push(hex(x)+" LDR-lit -> "+hex(w32(lit))); } }
      console.log("  loop "+hex(head)+".."+hex(a)+" ("+n+" insn) tail="+d.text+"   "+detail.join(" | "));
    }
  }
}
