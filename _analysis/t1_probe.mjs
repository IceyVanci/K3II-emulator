
// t1_probe.mjs — dump around literal-load sites for a target VA, with base-reload tracking.
import fs from "node:fs";
const a = process.argv.slice(2);
const file = a[0], target = parseInt(a[1], 16);
const gi = (n, d) => { const i = a.indexOf(n); return i >= 0 ? parseInt(a[i + 1], 16) : d; };
const BASE = gi("--base", 0x02000000);
const N = gi("--n", 0x18);
const b = fs.readFileSync(file);
const W = b.length >> 2; const rd = (i) => b.readUInt32LE(i * 4);
const hex = (n, w = 8) => "0x" + (n >>> 0).toString(16).padStart(w, "0");
const R = (n) => (n === 13 ? "sp" : n === 14 ? "lr" : n === 15 ? "pc" : "r" + n);
const COND = ["eq","ne","cs","cc","mi","pl","vs","vc","hi","ls","ge","lt","gt","le","","nv"];
const shifter = (w) => { const t=(w>>>5)&3,i=(w>>>7)&31,rm=w&15,rs=(w>>>8)&15;
  if (!((w>>>4)&1)) { if(t===0) return i? R(rm)+",lsl #"+i : R(rm); if(t===1) return R(rm)+",lsr #"+(i||32); if(t===2) return R(rm)+",asr #"+(i||32); return R(rm)+",ror #"+(i||32); }
  return R(rm)+","+["lsl","lsr","asr","ror"][t]+" "+R(rs); };
const rotr = (v,n)=> n===0? v>>>0 : ((v>>>n)|(v<<(32-n)))>>>0;
function dis(w, va) {
  const cond = w >>> 28, cs = COND[cond];
  if (w === 0xE320F000) return "nop";
  if (w === 0xE12FFF1E) return "bx lr";
  if (cond === 0xF) {
    if (((w>>>25)&7)===5) { let off=(w&0xFFFFFF)<<2; if(off&0x02000000) off|=0xFC000000; return "blx "+hex((va+8+off)>>>0); }
    return "uncond "+hex(w);
  }
  if ((w & 0x0FFFFFF0) === 0x012FFF10) return (w&0x20?"blx ":"bx  ")+R(w&15)+cs;
  if ((w & 0x0FF00000) === 0x03400000) return "movt"+cs+" "+R((w>>>12)&15)+",#0x"+((((w>>>16)&0xF)<<12)|(w&0xFFF)).toString(16).padStart(4,"0");
  if ((w & 0x0FF00000) === 0x03000000) return "movw"+cs+" "+R((w>>>12)&15)+",#0x"+((((w>>>16)&0xF)<<12)|(w&0xFFF)).toString(16).padStart(4,"0");
  if ((w & 0x0FC000F0) === 0x00000090) return "mul"+cs+" "+R((w>>>16)&15)+","+R(w&15)+","+R((w>>>8)&15);
  if ((w & 0x0E000090) === 0x00000090 && ((w>>>25)&7)!==0) {
    const P=(w>>>24)&1,U=(w>>>23)&1,I=(w>>>22)&1,Wr=(w>>>21)&1,L=(w>>>20)&1;
    const rn=(w>>>16)&15,rdf=(w>>>12)&15,sh=(w>>>5)&3;
    const op = L ? (sh===1?"ldrh":sh===2?"ldrsb":"ldrsh") : "strh";
    const off = I ? R(w&15) : "#"+((((w>>>8)&15)<<4)|(w&15));
    const sg = U?"":"-";
    if (!P) return op+cs+" "+R(rdf)+",["+R(rn)+"],"+sg+off;
    return op+cs+" "+R(rdf)+",["+R(rn)+","+sg+off+"]"+(Wr?"!":"");
  }
  const cls = (w>>>26)&3;
  if (cls === 0) {
    const I=(w>>>25)&1, opc=(w>>>21)&15, S=(w>>>20)&1, rn=(w>>>16)&15, rdf=(w>>>12)&15;
    const names=["and","eor","sub","rsb","add","adc","sbc","rsc","tst","teq","cmp","cmn","orr","mov","bic","mvn"];
    const nm=names[opc], noRd = opc>=8&&opc<=11;
    let op2 = I ? "#"+hex(rotr(w&0xFF,((w>>>8)&15)*2)) : shifter(w);
    if (opc===13 && I && ((w>>>8)&15)===0) op2 = "#"+(w&0xFF);
    const s = S ? (noRd?"":"s") : "";
    if (opc===13||opc===15) return nm+s+cs+" "+R(rdf)+","+op2;
    if (noRd) return nm+cs+" "+R(rn)+","+op2;
    return nm+s+cs+" "+R(rdf)+","+R(rn)+","+op2;
  }
  if (cls === 1) {
    const I=(w>>>25)&1,P=(w>>>24)&1,U=(w>>>23)&1,B=(w>>>22)&1,Wr=(w>>>21)&1,L=(w>>>20)&1;
    const rn=(w>>>16)&15,rdf=(w>>>12)&15;
    const base = B ? (L?"ldrb":"strb") : (L?"ldr":"str");
    if (!I) { const imm=w&0xFFF;
      if (rn===15) return base+cs+" "+R(rdf)+",[pc,#"+(U?"":"-")+hex(imm,3)+"]  ;lit="+hex((va+8+(U?imm:-imm))>>>0);
      if (P&&Wr) return base+cs+" "+R(rdf)+",["+R(rn)+","+(U?"":"-")+hex(imm,3)+"]!";
      if (!P) return base+cs+" "+R(rdf)+",["+R(rn)+"],"+(U?"":"-")+hex(imm,3);
      return base+cs+" "+R(rdf)+",["+R(rn)+","+(U?"":"-")+hex(imm,3)+"]";
    }
    const off=(U?"+":"-")+shifter(w);
    if (rn===15) { const t=hex(w); return base+cs+" "+R(rdf)+",[pc,"+off+"]"; }
    return base+cs+" "+R(rdf)+",["+R(rn)+","+off+"]"+(P&&Wr?"!":"");
  }
  if (((w>>>25)&7)===5) { let off=(w&0xFFFFFF)<<2; if(off&0x02000000) off|=0xFC000000; return (w&0x01000000?"bl ":"b  ")+cs+" "+hex((va+8+off)>>>0); }
  if (cls===2 && (w&0x02000000)===0) {
    const P=(w>>>24)&1,U=(w>>>23)&1,S=(w>>>22)&1,Wr=(w>>>21)&1,L=(w>>>20)&1;
    const rn=(w>>>16)&15,regs=w&0xFFFF;
    const mode=P&&U?"ib":P&&!U?"db":!P&&U?"ia":"da";
    const rl=[]; for(let i=0;i<16;i++) if(regs&(1<<i)) rl.push(R(i));
    return (L?"ldm":"stm")+mode+cs+" "+R(rn)+(Wr?"!":"")+(S?"^":"")+",{"+rl.join(",")+"}";
  }
  return "?word "+hex(w);
}
// which registers does instruction i write? (crude, ARM state)
function writes(w) {
  const out = new Set(); if ((w>>>28)===0xF) return out;
  const cls=(w>>>26)&3;
  if (cls===0) { const opc=(w>>>21)&15; if(!(opc>=8&&opc<=11)) out.add((w>>>12)&15); }
  else if (cls===1) { if ((w>>>20)&1) out.add((w>>>12)&15); }
  else if (cls===2 && (w&0x02000000)===0) { if((w>>>20)&1) for(let i=0;i<16;i++) if((w&0xFFFF)&(1<<i)) out.add(i); }
  if (((w&0x0FF00000)===0x03000000)||((w&0x0FF00000)===0x03400000)) out.add((w>>>12)&15);
  return out;
}
const lit = Buffer.alloc(4); lit.writeUInt32LE(target>>>0,0);
const sites=[]; let p=0; while((p=b.indexOf(lit,p))>=0){ if((p&3)===0) sites.push(p>>>2); p++; }
console.log("target "+hex(target)+"  literal sites: "+sites.length);
for (const w of sites) {
  const litAddr = BASE + w*4;
  // find nearest preceding ldr pc-relative that reaches litAddr (ARM state), scan back 0x400 words
  let found=-1, breg=-1;
  for (let i=Math.max(0,w-0x400); i<w; i++) {
    const ins = rd(i);
    if ((ins & 0x0F7F0000) !== 0x051F0000 && (ins & 0x0F7F0000) !== 0x059F0000) continue;
    const U=(ins>>>23)&1, imm=ins&0xFFF, pcv=BASE+i*4+8;
    if ((pcv + (U?imm:-imm))>>>0 === litAddr>>>0) { found=i; breg=(ins>>>12)&15; break; }
  }
  console.log("");
  if (found<0) { console.log("["+hex(litAddr)+"] no ARM ldr-literal ref found in 0x400 words back"); continue; }
  console.log("== lit "+hex(litAddr)+"  loaded at "+hex(BASE+found*4)+" into "+R(breg));
  for (let k=found; k<found+N; k++) {
    const va = BASE + k*4, w2 = rd(k);
    const wr = writes(w2);
    const loadv = ((w2&0x0F7F0000)===0x051F0000||(w2&0x0F7F0000)===0x059F0000);
    let tag = "";
    if (loadv) { const U=(w2>>>23)&1,imm=w2&0xFFF; tag = "   <-- lit "+hex((BASE+k*4+8+(U?imm:-imm))>>>0); }
    console.log("  "+hex(va)+"  "+(dis(w2,va)).padEnd(46)+tag+(wr.has(breg)&&k>found? "   [writes "+R(breg)+"]":""));
  }
}
