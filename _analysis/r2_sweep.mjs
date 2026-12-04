
import fs from "node:fs";
const b = fs.readFileSync("_research/k3ii_decoded.bin");
const B = 0x02000000;
const hx = (n) => "0x" + (n >>> 0).toString(16).padStart(8, "0");
let start = null, prev = null, runs = [];
for (let a = 0x02021000; a < 0x02021c00; a += 4) {
  const v = b.readUInt32LE(a - B);
  const inPage = (v >= 0xd0002000 && v < 0xd0003000);
  if (inPage && prev === null) { start = a; }
  if (inPage) prev = a;
  if (!inPage && prev !== null) { runs.push([start, prev]); start = null; prev = null; }
}
if (prev !== null) runs.push([start, prev]);
for (const [s, e] of runs) {
  const n = (e - s) / 4 + 1;
  const lo = b.readUInt32LE(s - B), hi = b.readUInt32LE(e - B);
  console.log("pool " + hx(s) + ".." + hx(e) + "  n=" + n + "  " + hx(lo) + ".." + hx(hi));
}
// same-page totals across whole image
let tot = 0, totAll = 0;
for (let o = 0; o + 4 <= b.length; o += 4) { const v = b.readUInt32LE(o); if (v >= 0xd0002000 && v < 0xd0003000) tot++; if (v >= 0xd0002000 && v < 0xd0003000) totAll++; }
console.log("0xD0002xxx literal words in image: " + tot);
