
import fs from "node:fs";
const b = fs.readFileSync("_research/k3ii_decoded.bin");
const B = 0x02000000;
const rd = (i) => b.readUInt32LE(i);
const hx = (n) => "0x" + (n >>> 0).toString(16).padStart(8, "0");
const rn = (i) => "r" + ((i >>> 12) & 15);
const DP = {0:"AND",1:"EOR",2:"SUB",3:"RSB",4:"ADD",5:"ADC",6:"SBC",7:"RSC",8:"TST",9:"TEQ",10:"CMP",11:"CMN",12:"ORR",13:"MOV",14:"BIC",15:"MVN"};
function dis(ins, a) {
  const c = (ins >>> 28) & 15;
  const s = (c === 0xE) ? "" : "[" + "eq ne cs cc mi pl vs vc hi ls ge lt gt le al nv".split(" ")[c] + "] ";
  if ((ins & 0x0F000000) === 0x03000000) {
    const op = (ins >>> 20) & 0xf;
    if (op === 0 || op === 4) {
      const imm16 = (((ins >>> 16) & 0xf) << 12) | (ins & 0xfff);
      return s + (op===0?"movw":"movt") + " " + rn(ins) + ", #0x" + imm16.toString(16);
    }
  }
  if ((ins & 0x0C000000) === 0x04000000) {
    const P=(ins>>>24)&1, U=(ins>>>23)&1, Bb=(ins>>>22)&1, W=(ins>>>21)&1, L=(ins>>>20)&1, Rn=(ins>>>16)&15, Rt=(ins>>>12)&15, imm=ins&0xfff;
    const m = (L?"ldr":"str") + (Bb?"b":"");
    const off = U ? imm : -imm;
    return s + m + " r" + Rt + ", [r" + Rn + (off>=0? ", #0x"+off.toString(16) : ", #-0x"+(-off).toString(16)) + "]" + (P?(W?"!":""):(W?"(post)!":"(post)"));
  }
  if ((ins & 0x0C000000) === 0x00000000) {
    const op=(ins>>>21)&15, I=(ins>>>25)&1, Rn=(ins>>>16)&15, Rd=(ins>>>12)&15;
    if (I) {
      let imm = ins & 0xff, ror = ((ins>>>8)&15)*2;
      imm = ((imm >>> ror) | (imm << (32-ror))) >>> 0;
      const one = (op===13||op===15||op===8||op===9||op===10||op===11);
      return s + DP[op].toLowerCase() + "s " + (one? "" : "r"+Rd+", ") + "r"+Rn + ", #0x" + imm.toString(16);
    }
    return s + DP[op].toLowerCase() + "s r"+Rd+", r"+Rn+", r"+(ins&15) + (((ins>>>5)&15)? ", lsl #"+((ins>>>7)&31) : "");
  }
  if ((ins & 0x0E000000) === 0x0A000000) {
    let off = ins & 0xffffff; if (off & 0x800000) off -= 0x1000000;
    const tgt = (a + 8 + off*4) >>> 0;
    return s + ((ins>>>24)&1? "bl " : "b ") + hx(tgt);
  }
  return s + ".word " + hx(ins);
}
function win(center, before, after) {
  const i0 = (center - B) / 4;
  for (let k = i0 - before; k <= i0 + after; k++) {
    const a = B + k*4, ins = rd(k*4);
    if (a < B || a >= B + b.length) continue;
    console.log("  " + (k === i0 ? ">>" : "  ") + " " + hx(a) + "  " + hx(ins) + "  " + dis(ins, a));
  }
}
console.log("=== 0x0200bf54 ===");
win(0x0200bf54, 18, 16);
console.log("");
console.log("=== 0x02020740 ===");
win(0x02020740, 16, 14);
