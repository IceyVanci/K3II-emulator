
import fs from "node:fs";
const F = { k1II: "_research/k1II_ext/k1II_v251_fwdc240b.bin", k3III: "_research/k3III_ext/k3III_v220_fwdc233b.bin" };
const isP = c => c >= 0x20 && c <= 0x7e;
// --- does a 64KiB window anywhere reach near-pure text? measure at 4KiB
for (const [k, p] of Object.entries(F)) {
  const b = fs.readFileSync(p);
  const BS = 4096, arr = [];
  for (let o = 0; o < b.length; o += BS) { const e = Math.min(o + BS, b.length); let c = 0; for (let i = o; i < e; i++) if (isP(b[i])) c++; arr.push([c/(e-o), o]); }
  const s = arr.map(x=>x[0]).sort((x,y)=>x-y);
  const q = f => s[Math.min(s.length-1, Math.floor(f*s.length))].toFixed(3);
  arr.sort((x,y)=>y[0]-x[0]);
  console.log("=== " + k + " 4KiB blocks=" + arr.length + " density min=" + q(0) + " p50=" + q(0.5) + " p99=" + q(0.99) + " max=" + arr[0][0].toFixed(3));
  console.log("   top5 blocks: " + arr.slice(0,5).map(([d,o])=>"0x"+o.toString(16)+"="+d.toFixed(3)).join(" "));
  for (const [d,o] of arr.slice(0,2)) {
    const seg = b.subarray(o, o+256);
    let t = ""; for (const c of seg) t += isP(c) ? String.fromCharCode(c) : ".";
    console.log("   @0x" + o.toString(16) + " [" + t + "]");
  }
  // count of blocks with density>0.6 (would indicate real plaintext)
  for (const th of [0.45,0.55,0.65,0.8]) console.log("   blocks density>" + th + ": " + arr.filter(([d])=>d>th).length);
}
