// r3_arm.mjs - minimal ARM (ARM state) decoder for R3 DDR analysis
import fs from "node:fs";
const FILE = process.env.K3BIN || "_research/k3ii_decoded.bin";
const BASE = 0x02000000;
const b = fs.readFileSync(FILE);
const w32 = (a) => b.readUInt32LE((a - BASE) >>> 0);
const hex = (n, k = 8) => "0x" + (n >>> 0).toString(16).padStart(k, "0");
const RN = (n) => (n === 13 ? "sp" : n === 14 ? "lr" : n === 15 ? "pc" : "r" + n);
const condName = ["eq","ne","cs","cc","mi","pl","vs","vc","hi","ls","ge","lt","gt","le","","nv"];
const rot = (v, r) => (((v >>> r) | (v << (32 - r))) >>> 0);
const dpImm = (ins) => rot(ins & 0xff, ((ins >>> 8) & 15) * 2);

export function dec(addr) {
  const ins = w32(addr);
  if (ins === 0 || ins === 0xffffffff) return { text: "(data)", kind: "data" };
  const cond = (ins >>> 28) & 15;
  const C = condName[cond] || "";
  if ((ins & 0x0e000000) === 0x0a000000) {
    const L = (ins >>> 24) & 1;
    let off = ins & 0xffffff; if (off & 0x800000) off |= ~0xffffff;
    const tgt = (addr + 8 + off * 4) >>> 0;
    return { text: (L ? "bl " : "b" + C + " ") + hex(tgt), kind: L ? "bl" : "bcc", cond, tgt, isCond: cond !== 14, L };
  }
  if ((ins & 0x0ffffff0) === 0x012fff10) return { text: "bx " + RN(ins & 15), kind: "bx" };
  if ((ins & 0x0ffffff0) === 0x012fff30) return { text: "blx " + RN(ins & 15), kind: "bx" };
  const P = (ins >>> 24) & 1, U = (ins >>> 23) & 1, Bb = (ins >>> 22) & 1, W = (ins >>> 21) & 1, L = (ins >>> 20) & 1;
  const Rn = (ins >>> 16) & 15, Rd = (ins >>> 12) & 15;
  if (((ins >>> 26) & 3) === 1 && (ins & 0x02000000) === 0) {
    const imm = ins & 0xfff;
    const mnem = L ? (Bb ? "ldrb" : "ldr") : (Bb ? "strb" : "str");
    const t = mnem + C + " " + RN(Rd) + ", [" + RN(Rn) + (imm ? (U ? ", #" + imm : ", #-" + imm) : "") + "]" + (!P ? "!" : "");
    return { text: t, kind: "mem", Rn, Rd, imm: U ? imm : -imm, L: L, B: Bb, u: U, P: P, W: W };
  }
  if (((ins >>> 26) & 3) === 3 && (ins & 0x04000000) === 0) {
    return { text: (L ? "ldr" : "str") + C + " " + RN(Rd) + ", [" + RN(Rn) + ", +r" + (ins & 15) + "]", kind: "memreg", Rn, Rd, L: L };
  }
  if ((ins & 0x0ff00000) === 0x03000000) { const i16 = (((ins >>> 16) & 15) << 12) | (ins & 0xfff); return { text: "movw" + C + " " + RN(Rd) + ", #" + hex(i16, 4), kind: "movw", Rd, imm: i16 }; }
  if ((ins & 0x0ff00000) === 0x03400000) { const i16 = (((ins >>> 16) & 15) << 12) | (ins & 0xfff); return { text: "movt" + C + " " + RN(Rd) + ", #" + hex(i16, 4), kind: "movt", Rd, imm: i16 }; }
  if (((ins >>> 26) & 3) === 0) {
    const op = (ins >>> 21) & 15, S = (ins >>> 20) & 1, I = (ins >>> 25) & 1;
    const mn = ["and","eor","sub","rsb","add","adc","sbc","rsc","tst","teq","cmp","cmn","orr","mov","bic","mvn"][op];
    const isTest = op >= 8 && op <= 11;
    let immV = null, o2;
    if (I) { immV = dpImm(ins); o2 = "#" + hex(immV); }
    else { o2 = RN(ins & 15); if (ins & 0x10) o2 += ", lsl #" + ((ins >>> 7) & 31); }
    const t = isTest ? mn + C + " " + RN(Rn) + ", " + o2
      : mn + C + (S ? "s" : "") + " " + RN(Rd) + ", " + (op === 13 || op === 15 ? o2 : RN(Rn) + ", " + o2);
    return { text: t, kind: isTest ? "test" : "dp", op, S, Rn, Rd, imm: immV, I, isMov: op === 13 && I === 1 };
  }
  return { text: "(other " + hex(ins) + ")", kind: "other" };
}
export { w32, hex, BASE };
