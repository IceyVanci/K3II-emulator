
// r1_armdis.mjs — minimal ARMv7-A (ARM state) disassembler for boot-region triage.
// Usage: node _analysis/r1_armdis.mjs <image> <startVA> <endVA> [--base 0x02000000]
import fs from "node:fs";
const a = process.argv.slice(2);
const file = a[0];
const start = parseInt(a[1], 16), end = parseInt(a[2], 16);
const bi = a.indexOf("--base");
const BASE = bi >= 0 ? parseInt(a[bi + 1], 16) : 0x02000000;
const b = fs.readFileSync(file);
const imgLo = BASE, imgHi = BASE + b.length;

const hex = (n, w = 8) => "0x" + (n >>> 0).toString(16).toUpperCase().padStart(w, "0");
const COND = ["eq","ne","cs","cc","mi","pl","vs","vc","hi","ls","ge","lt","gt","le","","nv"];
const R = (n) => (n === 13 ? "sp" : n === 14 ? "lr" : n === 15 ? "pc" : "r" + n);
const shifter = (w) => {
  const typ = (w >>> 5) & 3, imm = (w >>> 7) & 31, rm = w & 15, rs = (w >>> 8) & 15;
  if (((w >>> 4) & 1) === 0) {
    if (typ === 0) return imm ? R(rm) + ",lsl #" + imm : R(rm);
    if (typ === 1) return R(rm) + ",lsr #" + (imm || 32);
    if (typ === 2) return R(rm) + ",asr #" + (imm || 32);
    return R(rm) + ",ror #" + (imm || 32);
  }
  return R(rm) + "," + ["lsl","lsr","asr","ror"][typ] + " " + R(rs);
};
const rotr = (v, n) => n === 0 ? v >>> 0 : ((v >>> n) | (v << (32 - n))) >>> 0;
const P15NAME = (crn, crm, op2) => {
  if (crn === 0 && crm === 0 && op2 === 0) return "MIDR";
  if (crn === 0 && crm === 0 && op2 === 1) return "CTR";
  if (crn === 0 && crm === 0 && op2 === 5) return "MPIDR";
  if (crn === 1 && crm === 0 && op2 === 0) return "SCTLR";
  if (crn === 1 && crm === 0 && op2 === 1) return "ACTLR";
  if (crn === 9 && crm === 12 && op2 === 0) return "DTCM/aux";
  if (crn === 13 && crm === 0 && op2 === 0) return "FCSEIDR";
  if (crn === 13 && crm === 0 && op2 === 3) return "TLB ops";
  if (crn === 2 && crm === 0 && op2 === 0) return "TTBR0";
  if (crn === 2 && crm === 0 && op2 === 1) return "TTBR1";
  if (crn === 2 && crm === 0 && op2 === 2) return "TTBCR";
  if (crn === 15 && crm === 0 && op2 === 0) return "CBAR";
  return "";
};

function dis(w, va) {
  const cond = w >>> 28, cs = COND[cond];
  if (w === 0xE320F000) return "nop";
  if (w === 0xF57FF06F) return "dmb/dsb sy";
  if (w === 0xF57FF04F) return "dsb sy";
  if (w === 0xF57FF05F) return "dmb sy";
  if (w === 0xF57FF051) return "dmb ish";
  if (w === 0xF57FF06A) return "dmb ishst?";

  if (cond === 0xF) {
    if (((w >>> 25) & 7) === 5) {
      let off = (w & 0xFFFFFF) << 2;
      if (off & 0x02000000) off |= 0xFC000000;
      return "blx " + hex((va + 8 + off) >>> 0);
    }
    return "uncond " + hex(w);
  }

  if ((w & 0x0FFFFFF0) === 0x012FFF10) return (w & 0x20 ? "blx " : "bx  ") + R(w & 15) + cs;
  if ((w & 0x0FF000F0) === 0x016000F0) return "clz" + cs + " " + R((w>>>12)&15) + "," + R(w & 15);
  if ((w & 0x0FF00000) === 0x01000000) return "mrs" + cs + " " + R((w>>>12)&15) + "," + ((w>>>22)&1 ? "SPSR":"CPSR");
  if ((w & 0x0FB00000) === 0x03200000) return "msr" + cs + " " + ((w>>>22)&1 ? "SPSR_":"CPSR_") + "c, " + (w & 0xFF);
  if ((w & 0x0FF00000) === 0x03400000) return "movt"+cs+" "+R((w>>>12)&15)+",#0x"+((((w>>>16)&0xF)<<12)|(w&0xFFF)).toString(16).toUpperCase();
  if ((w & 0x0FF00000) === 0x03000000) return "movw"+cs+" "+R((w>>>12)&15)+",#0x"+((((w>>>16)&0xF)<<12)|(w&0xFFF)).toString(16).toUpperCase();
  if ((w & 0x0FC000F0) === 0x00000090) return "mul"+cs+" "+R((w>>>16)&15)+","+R(w&15)+","+R((w>>>8)&15);
  if ((w & 0x0FC000F0) === 0x00200090) return "mla"+cs+" "+R((w>>>16)&15)+","+R(w&15)+","+R((w>>>8)&15)+","+R((w>>>12)&15);
  if ((w & 0x0F8000F0) === 0x00800090) return "umull"+cs+" "+R((w>>>12)&15)+","+R((w>>>16)&15);

  // extra load/store (halfword / signed)
  if ((w & 0x0E000090) === 0x00000090) {
    const P=(w>>>24)&1,U=(w>>>23)&1,I=(w>>>22)&1,W=(w>>>21)&1,L=(w>>>20)&1;
    const rn=(w>>>16)&15, rd=(w>>>12)&15, sh=(w>>>5)&3;
    const op = L ? (sh===1?"ldrh":sh===2?"ldrsb":"ldrsh") : "strh";
    const off = I ? R(w & 15) : "#" + ((((w>>>8)&15)<<4)|(w&15));
    const sign = U?"":"-";
    if (!P) return op+cs+" "+R(rd)+",["+R(rn)+"],"+sign+off;
    return op+cs+" "+R(rd)+",["+R(rn)+","+sign+off+"]"+(W?"!":"");
  }

  const cls = (w >>> 26) & 3;

  if (cls === 0) {
    const I = (w >>> 25) & 1, opc = (w >>> 21) & 15, S = (w >>> 20) & 1;
    const rn = (w >>> 16) & 15, rd = (w >>> 12) & 15;
    const names = ["and","eor","sub","rsb","add","adc","sbc","rsc","tst","teq","cmp","cmn","orr","mov","bic","mvn"];
    const nm = names[opc], noRd = opc >= 8 && opc <= 11;
    let op2 = I ? "#" + hex(rotr(w & 0xFF, ((w >>> 8) & 15) * 2)) : shifter(w);
    if (opc === 13 && I && ((w >>> 8) & 15) === 0) op2 = "#" + (w & 0xFF);
    const s = S ? (noRd ? "" : "s") : "";
    if (opc === 13 || opc === 15) return nm + s + cs + " " + R(rd) + "," + op2;
    if (noRd) return nm + cs + " " + R(rn) + "," + op2;
    return nm + s + cs + " " + R(rd) + "," + R(rn) + "," + op2;
  }

  if (cls === 1) {
    const I=(w>>>25)&1,P=(w>>>24)&1,U=(w>>>23)&1,B=(w>>>22)&1,W=(w>>>21)&1,L=(w>>>20)&1;
    const rn=(w>>>16)&15, rd=(w>>>12)&15;
    const base = B ? (L?"ldrb":"strb") : (L?"ldr":"str");
    if (!I) {
      const imm = w & 0xFFF;
      if (rn === 15) { const t = ((va + 8) + (U ? imm : -imm)) >>> 0; return base + cs + " " + R(rd) + ",[r15,#" + (U?"":"-") + hex(imm,3) + "]  ;lit=" + hex(t); }
      const off = "#" + (U?"":"-") + hex(imm,3);
      if (P && W) return base+cs+" "+R(rd)+",["+R(rn)+","+off+"]!";
      if (!P) return base+cs+" "+R(rd)+",["+R(rn)+"],"+off;
      return base+cs+" "+R(rd)+",["+R(rn)+","+off+"]";
    }
    const off = (U?"+":"-") + shifter(w);
    if (rn === 15) return base+cs+" "+R(rd)+",[r15,"+off+"]";
    return base+cs+" "+R(rd)+",["+R(rn)+","+off+"]"+(P&&W?"!":"");
  }

  if (((w >>> 25) & 7) === 5) {
    let off = (w & 0xFFFFFF) << 2;
    if (off & 0x02000000) off |= 0xFC000000;
    return (w & 0x01000000 ? "bl " : "b  ") + cs + " " + hex((va + 8 + off) >>> 0);
  }

  if (cls === 2 && (w & 0x02000000) === 0) {
    const P=(w>>>24)&1,U=(w>>>23)&1,S=(w>>>22)&1,W=(w>>>21)&1,L=(w>>>20)&1;
    const rn=(w>>>16)&15, regs=w&0xFFFF;
    const mode = P&&U?"ib":P&&!U?"db":!P&&U?"ia":"da";
    const rl=[]; for (let i=0;i<16;i++) if (regs & (1<<i)) rl.push(R(i));
    return (L?"ldm":"stm")+mode+cs+" "+R(rn)+(W?"!":"")+(S?"^":"")+",{"+rl.join(",")+"}";
  }

  if (cls === 3) {
    const opc1=(w>>>21)&7, crn=(w>>>16)&15, crd=(w>>>12)&15, crm=(w&15), opc2=(w>>>5)&7, L=(w>>>20)&1, p=(w>>>8)&15;
    if (p === 15) {
      const nm = P15NAME(crn, crm, opc2);
      return (L?"mrc":"mcr")+cs+" p15,"+opc1+","+R(crd)+",c"+crn+",c"+crm+","+opc2+(nm?"   ;"+nm:"");
    }
    return (L?"mrc":"mcr")+cs+" p"+p+","+opc1+","+R(crd)+",c"+crn+",c"+crm+","+opc2+(p>=10?"   ;VFP/NEON":"");
  }

  if (cls === 3 && ((w >>> 24) & 15) === 15) return "svc" + cs + " #" + (w & 0xFFFFFF);
  return "dw " + hex(w);
}

const out = [];
for (let va = start; va < end; va += 4) {
  const o = va - BASE;
  if (o < 0 || o + 4 > b.length) { out.push(hex(va) + "  <outside image>"); break; }
  const w = b.readUInt32LE(o);
  let s = dis(w, va);
  const m = /;lit=(0x[0-9A-F]{8})/.exec(s);
  if (m) {
    const t = parseInt(m[1], 16), to = (t - BASE) >>> 0;
    if (to + 4 <= b.length) {
      const v = b.readUInt32LE(to);
      s += "   [" + hex(t) + "]=" + hex(v);
      if (v >= imgLo && v < imgHi) s += " (in-image)";
    } else s += "   [outside image]";
  }
  out.push(hex(va) + "  " + w.toString(16).toUpperCase().padStart(8,"0") + "  " + s);
}
console.log(out.join("\n"));