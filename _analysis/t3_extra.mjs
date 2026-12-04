
import fs from "node:fs";
const b=fs.readFileSync("_research/k3ii_decoded.bin");
const BASE=0x02000000;
const hx=n=>"0x"+(n>>>0).toString(16).toUpperCase().padStart(8,"0");
const w=a=>b.readUInt32LE(a-BASE);
console.log("== literals used by the str r4,[r1] run ==");
for(const a of [0x022E7728,0x022E772C,0x022E7730,0x022E7734,0x022E7740,0x022E7768,0x022E7818,0x022E781C,0x022E7820,0x022E7824]) console.log("  "+hx(a)+" = "+hx(w(a)));
console.log("\n== all [r2,#imm] hits in 60-instr window from 0x02000280 (with PC) ==");
for(let k=(0x02000280-BASE)>>2;k<(0x02000280-BASE)/4+60;k++){
  const a=BASE+k*4,ins=b.readUInt32LE(k*4);
  if(((ins>>>25)&7)!==2)continue;
  const P=(ins>>>24)&1,U=(ins>>>23)&1,Rn=(ins>>>16)&15,imm=ins&0xFFF,L=(ins>>>20)&1;
  if(!P||!U||Rn!==2)continue;
  console.log("  "+hx(a)+"  "+(L?"ldr":"str")+" r"+((ins>>>12)&15)+", [r2+#0x"+imm.toString(16)+"]");
}
console.log("\n== pointer table @0x02153540 ==");
for(let a=0x02153540;a<=0x02153580;a+=4) console.log("  "+hx(a)+" = "+hx(w(a)));
console.log("\n== code blob 0x02000000..0x02000090 ==");
for(let a=0x02000000;a<=0x02000090;a+=4) console.log("  "+hx(a)+" = "+hx(w(a)));
console.log("\n== 0xF8101000 (相邻块, 仅记录) refs: 0x020B62F0 r1 ==");
for(let k=(0x020B62F0-BASE)>>2;k<(0x020B62F0-BASE)/4+10;k++){
  const a=BASE+k*4,ins=b.readUInt32LE(k*4);
  const P=(ins>>>24)&1,U=(ins>>>23)&1,Rn=(ins>>>16)&15,imm=ins&0xFFF,L=(ins>>>20)&1;
  if(((ins>>>25)&7)===2&&P&&U&&Rn===1) console.log("  "+hx(a)+"  "+(L?"ldr":"str")+" r"+((ins>>>12)&15)+", [r1+#0x"+imm.toString(16)+"]");
}
