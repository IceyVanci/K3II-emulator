
import fs from "node:fs";
const b = fs.readFileSync("_research/k3ii_decoded.bin");
const B = 0x02000000;
const rd = (i) => b.readUInt32LE(i);
const hx = (n) => "0x" + (n >>> 0).toString(16).padStart(8, "0");
let nw=0, nt=0;
function movScan(hi) {
  const out = [];
  for (let o = 0; o + 4 <= b.length; o += 4) {
    const ins = rd(o);
    if ((ins & 0x0F000000) !== 0x03000000) continue;      // cond=1110, 0011
    const op = (ins >>> 20) & 0xf;                         // 0 = MOVW, 4 = MOVT
    if (op !== 0 && op !== 4) continue;
    const imm16 = (((ins >>> 16) & 0xf) << 12) | (ins & 0xfff);
    if (imm16 !== (hi & 0xffff)) continue;
    out.push({ a: B + o, k: op === 0 ? "MOVW" : "MOVT", rd: (ins >>> 12) & 15 });
  }
  return out;
}
for (const hi of [0xd008, 0xd0a8, 0xd000, 0xd001]) {
  const r = movScan(hi);
  const w = r.filter(x=>x.k==="MOVW").length, t = r.filter(x=>x.k==="MOVT").length;
  console.log("imm16=0x" + hi.toString(16) + "  n=" + r.length + " (MOVW=" + w + ", MOVT=" + t + ")");
  for (const x of r.slice(0,10)) console.log("    " + hx(x.a) + " " + x.k + " r" + x.rd);
}
