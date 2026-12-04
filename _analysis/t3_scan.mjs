
import fs from "node:fs";
const b = fs.readFileSync("_research/k3ii_decoded.bin");
const BASE=0x02000000, WORDS=b.length>>2;
const hx=n=>"0x"+(n>>>0).toString(16).toUpperCase().padStart(8,"0");
// pass 1: ARM ldr pc-rel -> map literalAddr -> [{insAddr, rd}]
const refs=new Map();
for(let i=0;i<WORDS;i++){
  const w=b.readUInt32LE(i*4);
  if(((w>>>25)&7)!==2) continue;
  const P=(w>>>24)&1,U=(w>>>23)&1,B=(w>>>22)&1,W=(w>>>21)&1,L=(w>>>20)&1,Rn=(w>>>16)&15,Rt=(w>>>12)&15,imm=w&0xFFF;
  if(!P||W||B||!L||Rn!==15) continue;
  const a=BASE+i*4, tgt=(a+8+(U?imm:-imm))>>>0;
  if(!refs.has(tgt)) refs.set(tgt,[]);
  refs.get(tgt).push({insAddr:a, rd:Rt, kind:"ARM"});
}
// Thumb LDR literal 0x48xx..0x4Fxx
const threfs=new Map();
for(let i=0;i<WORDS;i++){
  for(const half of [0,2]){
    const h=b.readUInt16LE(i*4+half); const a=BASE+i*4+half;
    if(h>=0x4800&&h<=0x4FFF){
      const rt=(h>>8)&7, imm=(h&0xFF)*4; const tgt=((a+4)&~3)+imm;
      if(!threfs.has(tgt)) threfs.set(tgt,[]); threfs.get(tgt).push({insAddr:a, rd:rt, kind:"Thumb16"});
    }
  }
}
// MOVW/MOVT
const mw=[];
for(let i=0;i<WORDS;i++){
  const w=b.readUInt32LE(i*4);
  if((w&0x0FF00000)===0x03000000||(w&0x0FF00000)===0x03400000){
    const isT=(w&0x0FF00000)===0x03400000, imm4=(w>>>16)&15, imm12=w&0xFFF, v=((imm4<<12)|imm12)>>>0;
    mw.push({i, addr:BASE+i*4, rd:(w>>>12)&15, isT, v});
  }
}
// find any 32-bit immediate address in 0xF8100000..0xF8200000 as literal-pool word
const consts=[];
for(let i=0;i<WORDS;i++){
  const v=b.readUInt32LE(i*4);
  if(v>=0xF8100000&&v<0xF8200000) consts.push({i, addr:BASE+i*4, v});
}
console.log("== 字面量池中出现 0xF8100000..0xF81FFFFF 的值： "+consts.length+" 个");
for(const c of consts){
  const r=refs.get(c.addr)||[]; const t=threfs.get(c.addr)||[];
  console.log("  lit "+hx(c.addr)+" = "+hx(c.v)+"  ARMrefs="+r.map(x=>hx(x.insAddr)+"/r"+x.rd).join(",")+ "  Thumbrefs="+t.map(x=>hx(x.insAddr)+"/r"+x.rd).join(","));
}
console.log("\n== MOVW/MOVT 立即数（全部，用于判定是否构造 0xF81x 地址）==");
console.log("  总数 "+mw.length);
const hi=mw.filter(m=>m.v===0xF810||m.v===0xF820||m.v===0xF811);
console.log("  imm 构造 0xF810/0xF811/0xF820 的: "+hi.map(m=>hx(m.addr)+(m.isT?"/MOVT":"/MOVW")+" r"+m.rd).join(", "));
