
// r1_sites.mjs — literal-site lister + direct BL/B call-site finder (ARM state, 32-bit only).
// Usage: node _analysis/r1_sites.mjs <image> lit <hex> [--span 0x2000]
//        node _analysis/r1_sites.mjs <image> call <hex>
//        node _analysis/r1_sites.mjs <image> str <hex>          (find STR whose literal base == hex)
import fs from "node:fs";
const a = process.argv.slice(2);
const file = a[0], mode = a[1], val = parseInt(a[2], 16) >>> 0;
const si = a.indexOf("--span");
const SPAN = si >= 0 ? parseInt(a[si + 1], 16) : 0x2000;
const BASE = 0x02000000;
const b = fs.readFileSync(file);
const words = b.length >> 2;
const rd = (i) => b.readUInt32LE(i * 4);
const hx = (n) => "0x" + (n >>> 0).toString(16).toUpperCase().padStart(8, "0");

if (mode === "lit") {
  const buf = Buffer.alloc(4); buf.writeUInt32LE(val, 0);
  const sites = []; let p = 0;
  while ((p = b.indexOf(buf, p)) >= 0) { if ((p & 3) === 0) sites.push(p); p++; }
  console.log("value " + hx(val) + "  literal sites (aligned) = " + sites.length);
  for (const s of sites) console.log("  file " + hx(s, 6) + "  VA " + hx(BASE + s));
  // which are pc-relative loaded
  console.log("-- pc-relative LDR references --");
  let n = 0;
  for (const s of sites) {
    const litVA = BASE + s;
    for (let i = Math.max(0, (s >> 2) - (SPAN >> 2)); i < (s >> 2); i++) {
      const ins = rd(i);
      if ((ins & 0x0F7F0000) !== 0x051F0000 && (ins & 0x0F7F0000) !== 0x059F0000) continue;
      const U = (ins >>> 23) & 1, imm = ins & 0xFFF, pcv = BASE + i * 4 + 8;
      if (((pcv + (U ? imm : -imm)) >>> 0) === litVA) { console.log("  " + hx(BASE + i * 4) + "  r" + ((ins >>> 12) & 15) + " <- [" + hx(litVA) + "]"); n++; break; }
    }
  }
  console.log("  refs = " + n);
}

if (mode === "call") {
  const out = [];
  for (let i = 0; i < words; i++) {
    const w = rd(i);
    if ((w & 0x0F000000) !== 0x0B000000) continue;   // B / BL (cond ignored: top nibble must be cond 1110)
    if ((w >>> 28) !== 0xE) continue;
    let off = (w & 0xFFFFFF) << 2;
    if (off & 0x02000000) off |= 0xFC000000;
    const t = (BASE + i * 4 + 8 + off) >>> 0;
    if (t === val) out.push(hx(BASE + i * 4) + "  " + ((w & 0x01000000) ? "bl" : "b "));
  }
  console.log("direct B/BL to " + hx(val) + " : " + out.length);
  for (const o of out) console.log("  " + o);
}
