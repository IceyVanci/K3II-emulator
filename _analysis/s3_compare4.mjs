
import fs from "node:fs";
const out = {};
const ent = (x) => { const c = new Array(256).fill(0); for (const v of x) c[v]++; let e = 0; for (const n of c) if (n) { const p = n / x.length; e -= p * Math.log2(p); } return +e.toFixed(3); };
const RAW = "_research/px_fw/fwdc224b.bin";
const r = fs.readFileSync(RAW);
out.raw = { path: RAW, size: r.length, hex: "0x" + r.length.toString(16) };
out.rawChunks = [];
for (let i = 0; i * (1 << 20) < r.length; i++) {
  const s = r.subarray(i << 20, Math.min((i + 1) << 20, r.length));
  let z = 0, f = 0; for (const v of s) { if (v === 0) z++; else if (v === 255) f++; }
  out.rawChunks.push({ MiB: i, len: s.length, h: ent(s), zeroPct: +(100 * z / s.length).toFixed(1), ffPct: +(100 * f / s.length).toFixed(1) });
}
out.rawDecodedMatchesSize = r.length === 33615872;

// 类名首次出现位置的分布
const CLS_RE = /C[A-Z][A-Za-z0-9_]{2,34}(Driver|Manager|Service|Factory|Control|Info|Data|Base|Task|Handler)/g;
function clsPos(buf) { const t = buf.toString("latin1"); const m = new Map(); CLS_RE.lastIndex = 0; let x; while ((x = CLS_RE.exec(t)) !== null) if (!m.has(x[0])) m.set(x[0], x.index); return m; }
for (const [tag, p] of [["A", "_research/k3ii_decoded.bin"], ["B", "_research/p645z_decoded.bin"]]) {
  const buf = fs.readFileSync(p);
  const m = clsPos(buf);
  const hist = new Map();
  for (const [, o] of m) { const b = Math.floor(o / 0x10000); hist.set(b, (hist.get(b) || 0) + 1); }
  const top = [...hist].sort((x, y) => y[1] - x[1]).slice(0, 8).map(([b, n]) => ["0x" + ((0x02000000 + b * 0x10000) >>> 0).toString(16), n]);
  const offs = [...m.values()].sort((x, y) => x - y);
  out["clsDist" + tag] = { names: m.size, topPages: top, min: "0x" + (0x02000000 + offs[0]).toString(16), max: "0x" + (0x02000000 + offs[offs.length - 1]).toString(16) };
}
// 两处注册表区（K-3 II 的 0x20d19c2 附近、645Z 的 0x20ad181 附近）上下文串
function ctx(p, addr, before, after) {
  const buf = fs.readFileSync(p); const o = addr - 0x02000000;
  const s = buf.toString("latin1", Math.max(0, o - before), Math.min(buf.length, o + after));
  return s.replace(/[^\x20-\x7e]/g, ".").slice(0, after + before);
}
out.ctxA = ctx("_research/k3ii_decoded.bin", 0x20d19c2 - 0x60, 0x60, 0x300);
out.ctxB = ctx("_research/p645z_decoded.bin", 0x20ad181 - 0x60, 0x60, 0x300);
fs.writeFileSync("_analysis/s3_sets4.json", JSON.stringify(out, null, 1));
console.log(JSON.stringify(out, null, 1));
