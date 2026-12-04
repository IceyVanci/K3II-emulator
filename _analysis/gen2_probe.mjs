
import fs from "node:fs";
const FILES = { k1II: "_research/k1II_ext/k1II_v251_fwdc240b.bin", k3III: "_research/k3III_ext/k3III_v220_fwdc233b.bin" };
const isP = c => c >= 0x20 && c <= 0x7e;
for (const [k, p] of Object.entries(FILES)) {
  const b = fs.readFileSync(p);
  console.log("=== " + k + " " + p + " size=" + b.length);
  // block printable density, 64KiB
  const BS = 65536, dens = [];
  for (let o = 0; o < b.length; o += BS) {
    const e = Math.min(o + BS, b.length); let c = 0;
    for (let i = o; i < e; i++) if (isP(b[i])) c++;
    dens.push(c / (e - o));
  }
  dens.sort((x, y) => x - y);
  const q = f => dens.length ? dens[Math.min(dens.length - 1, Math.floor(f * dens.length))].toFixed(4) : "-";
  console.log("  blocks=" + dens.length + " printable-density min=" + q(0) + " p10=" + q(0.1) + " median=" + q(0.5) + " p90=" + q(0.9) + " max=" + q(0.999));
  // find seams: printable-run, gap<=3, printable-run
  const gaps = {};
  let n = b.length, i = 0; const runs = [];
  while (i < n) { if (!isP(b[i])) { i++; continue; } let j = i; while (j < n && isP(b[j])) j++; runs.push([i, j]); i = j; }
  for (let z = 1; z < runs.length; z++) { const g = runs[z][0] - runs[z - 1][1]; gaps[g] = (gaps[g] || 0) + 1; }
  const tot = runs.length - 1;
  console.log("  runs=" + runs.length + " gapHist(g=0..5)=" + [0,1,2,3,4,5].map(g => g + ":" + (gaps[g]||0) + "(" + ((gaps[g]||0)/tot*100).toFixed(1) + "%)").join(" "));
  // seam sample: gap==2, show token value distribution top10
  const tok = new Map();
  for (let z = 1; z < runs.length; z++) { const g = runs[z][0] - runs[z-1][1]; if (g === 2) { const v = b[runs[z-1][1]] | (b[runs[z-1][1]+1] << 8); tok.set(v, (tok.get(v)||0)+1); } }
  const tk = [...tok.entries()].sort((a,c)=>c[1]-a[1]).slice(0,10);
  console.log("  gap2-tokens distinct=" + tok.size + " top10=" + tk.map(([v,c])=>"0x"+v.toString(16).padStart(4,"0")+"x"+c).join(" "));
  // where is "pyright"/"Copyri"
  for (const w of ["Copyri", "pyright", "opyright"]) {
    let idx = b.indexOf(w, 0, "latin1"); const hits = [];
    while (idx >= 0 && hits.length < 3) { hits.push(idx); idx = b.indexOf(w, idx + 1, "latin1"); }
    console.log("  '" + w + "' first hits: " + hits.map(o => "0x" + o.toString(16)).join(","));
  }
}
