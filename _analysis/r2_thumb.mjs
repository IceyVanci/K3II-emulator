
import fs from "node:fs";
const b = fs.readFileSync("_research/k3ii_decoded.bin");
const B = 0x02000000;
const hx = (n) => "0x" + (n >>> 0).toString(16).padStart(8, "0");
const want = new Map([[0x02666572,"CLKSTOP_B"],[0x026665a6,"CLKSTOP_D"],[0x026665da,"CLKSTOP_E"]]);
const hits = [];
const rd16 = (o) => b.readUInt16LE(o);
for (let o = 0; o + 2 <= b.length; o += 2) {
  const h = rd16(o), a = B + o;
  let t = null, k = null;
  if ((h & 0xF800) === 0xA000) { t = ((a + 4) & ~3) + (h & 0xff) * 4; k = "thumb ADR"; }
  else if ((h & 0xF800) === 0x4800) { t = ((a + 4) & ~3) + (h & 0xff) * 4; k = "thumb LDR-literal"; }
  else if ((h & 0xF800) === 0xF000 && (rd16(o+2) & 0xD000) === 0xD000) { k = "thumb32?"; }
  if (t !== null && want.has(t >>> 0)) hits.push({ a, t: t >>> 0, k, name: want.get(t >>> 0) });
}
console.log("thumb refs to CLKSTOP strings: " + hits.length);
for (const h of hits.slice(0,10)) console.log("  " + hx(h.a) + " " + h.k + " -> " + hx(h.t) + " " + h.name);
