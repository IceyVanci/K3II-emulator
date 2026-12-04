// r1_cp15.mjs — list p15 coprocessor register accesses of a given shape.
// Usage: node _analysis/r1_cp15.mjs <image> <crn> <crm> <opc2>
import fs from "node:fs";
const a = process.argv.slice(2);
const b = fs.readFileSync(a[0]);
const crn = parseInt(a[1], 16), crm = parseInt(a[2], 16), opc2 = parseInt(a[3], 16);
const n = b.length >> 2; const out = [];
for (let i = 0; i < n; i++) {
  const w = b.readUInt32LE(i * 4);
  if ((w >>> 28) !== 0xE) continue;
  if (((w >>> 24) & 0xF) !== 0xE) continue;
  const p = (w >>> 8) & 0xF; if (p !== 15) continue;
  if (((w >>> 16) & 0xF) !== crn) continue;
  if ((w & 0xF) !== crm) continue;
  if (((w >>> 5) & 7) !== opc2) continue;
  out.push("0x" + (0x02000000 + i * 4).toString(16).toUpperCase().padStart(8, "0") + "  " + (((w >>> 20) & 1) ? "MRC" : "MCR") + " r" + ((w >>> 12) & 15) + " 0x" + w.toString(16).toUpperCase());
}
console.log("p15 c" + crn + ",c" + crm + "," + opc2 + " : " + out.length);
console.log(out.join("\n"));
