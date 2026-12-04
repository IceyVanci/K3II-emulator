
import fs from "node:fs";
const b = fs.readFileSync("_research/k1II_ext/k1II_v251_fwdc240b.bin");
const isP = c => c >= 0x20 && c <= 0x7e;
function txt(o, n) { let t=""; for (let i=o;i<o+n && i<b.length;i++){ const c=b[i]; t += (isP(c)||c===0x0a)? (c===0x0a?"\n":String.fromCharCode(c)) : (c===0?"\u00b7":"."); } return t; }
// locate extent of the high-density table: walk backwards/forwards from 0x802000
let lo = 0x802000, hi = 0x802000;
const dense = o => { let c=0; for(let i=o;i<o+4096&&i<b.length;i++) if(isP(b[i])||b[i]===0x0a) c++; return c/4096; };
while (lo > 0 && dense(lo-4096) > 0.5) lo -= 4096;
while (hi < b.length-4096 && dense(hi) > 0.5) hi += 4096;
console.log("dense-run extent: 0x" + lo.toString(16) + " .. 0x" + hi.toString(16) + "  (" + (hi-lo) + " bytes)");
console.log("--- first 1200 bytes of that run ---");
console.log(txt(lo, 1200));
