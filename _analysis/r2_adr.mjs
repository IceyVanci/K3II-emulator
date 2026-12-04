
import fs from "node:fs";
const b = fs.readFileSync("_research/k3ii_decoded.bin");
const B = 0x02000000;
const rd = (i) => b.readUInt32LE(i);
const hx = (n) => "0x" + (n >>> 0).toString(16).padStart(8, "0");
const want = new Map([[0x02666572,"CLKSTOP_B"],[0x026665a6,"CLKSTOP_D"],[0x026665da,"CLKSTOP_E"]]);
const hits = [];
for (let o = 0; o + 4 <= b.length; o += 4) {
  const ins = rd(o), a = B + o;
  if ((ins & 0x0FEF0000) === 0x028F0000 || (ins & 0x0FEF0000) === 0x024F0000) {
    const sub = (ins & 0x00400000) !== 0;
    const imm8 = ins & 0xff, ror = ((ins >>> 8) & 15) * 2;
    const imm = ((imm8 >>> ror) | (imm8 << (32 - ror))) >>> 0;
    const t = (a + 8 + (sub ? -imm : imm)) >>> 0;
    if (want.has(t)) hits.push({ a, t, name: want.get(t), k: "ADD/SUB pc" });
  }
}
console.log("refs to CLKSTOP strings: " + hits.length);
for (const h of hits) console.log("  " + hx(h.a) + " -> " + hx(h.t) + "  " + h.name);
// also: who references 0xD0001000 near those sites?
