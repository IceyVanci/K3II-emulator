// r3_final.mjs - DDR/PHY 访问序列 + 轮询点 + 写后读
import fs from "node:fs";
import { dec } from "./r3_arm.mjs";
const BASE=0x02000000, b=fs.readFileSync("_research/k3ii_decoded.bin");
const w32=(a)=>b.readUInt32LE((a-BASE)>>>0);
const hex=(n,k=8)=>"0x"+(n>>>0).toString(16).padStart(k,"0");
const inWin=(a)=>(a>=0x20050000&&a<0x2005B000)||(a>=0x20060000&&a<0x2006B000);

function analyze(lo,hi,label){
  console.log("\n######## "+label+"  ["+hex(lo)+","+hex(hi)+")");
  const reg={}; const log=[]; const loops=[];
  for(let a=lo;a<hi;a+=4){
    const d=dec(a);
    if(d.kind==="bcc"&&d.tgt!==undefined&&d.tgt<a&&d.tgt>=lo&&a-d.tgt<=0x100) loops.push([d.tgt,a]);
    if(d.kind==="mem"&&d.Rn===15&&d.L){ const lit=(a+8+d.imm)>>>0; reg[d.Rd]={lit,val:w32(lit)}; }
    else if(d.kind==="mem"&&d.P&&d.imm!==undefined){
      const s=reg[d.Rn];
      if(s&&s.val!==undefined&&inWin((s.val+d.imm)>>>0)){
        const abs=(s.val+d.imm)>>>0;
        let valtxt="";
        if(!d.L){ // 找上一次 mov imm / ldr-lit 赋给 d.Rd
          valtxt=" = "+ (reg["v"+d.Rd]!=null?hex(reg["v"+d.Rd]):"?");
        }
        log.push({a,abs,L:d.L,B:d.B,ins:d.text,val:valtxt});
      }
    }
    if(d.kind==="dp"&&d.op===13&&d.imm!==null){ reg["v"+d.Rd]=d.imm; }
    else if(d.kind==="mem"&&d.Rn===15&&d.L){ const lit=(a+8+d.imm)>>>0; reg["v"+d.Rd]=undefined; }
    else if(d.kind==="dp"&&d.Rd!==undefined&&typeof d.Rd==="number"){ reg["v"+d.Rd]=undefined; }
  }
  for(const x of log){
    const inLoop=loops.filter(([h,t])=>x.a>=h&&x.a<=t).map(([h,t])=>hex(h)+".."+hex(t)).join(",");
    console.log("  "+hex(x.a)+"  "+(x.L?"R32":"W32")+" "+hex(x.abs)+"  off="+hex(x.abs-(x.abs<0x20060000?0x20050000:0x20060000),4)+(x.L?"":"  val"+x.val)+"   "+x.ins+(inLoop?"   [loop "+inLoop+"]":""));
  }
  console.log("  -- 循环 --");
  for(const [h,t] of loops){
    const body=[]; for(let x=h;x<=t;x+=4) body.push(dec(x).text);
    console.log("    "+hex(h)+".."+hex(t)+" ("+(t-h)/4+1+" insn): "+body.join(" ; "));
  }
  return log;
}
analyze(0x02020800,0x02021200,"copy A");
analyze(0x022e7100,0x022e7900,"copy B");
