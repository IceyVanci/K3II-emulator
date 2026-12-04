
import fs from "node:fs";
const a = fs.readFileSync("_research/k3ii_decoded.bin");
const b = fs.readFileSync("_research/p645z_decoded.bin");
const BASE = 0x02000000, cut = a.length;
const out = {};

// 1) 有效内容边界（最后一个"非 0x00/0xFF"字节）
const lastData = (buf, from, to) => { for (let i = to - 1; i >= from; i--) if (buf[i] !== 0 && buf[i] !== 255) return i; return -1; };
out.lastDataA = "0x" + (BASE + lastData(a, 0, a.length - 0x10000)).toString(16);
out.lastDataB_primary = "0x" + (BASE + lastData(b, 0, 0x2000000)).toString(16);
out.primaryEndAddr = "0x" + (BASE + 0x2000000).toString(16);

// 2) B 的额外 16 MiB 分段图（64K 粒度，合并同类）
const B64 = 1 << 16; const cls = (s) => { let z = 0, f = 0; for (const v of s) { if (v === 0) z++; else if (v === 255) f++; } return z === s.length ? "00" : f === s.length ? "FF" : "MX"; };
const segs = []; let prev = null, st = cut;
for (let o = cut; o + B64 <= b.length; o += B64) {
  const k = cls(b.subarray(o, o + B64));
  if (k !== prev) { if (prev !== null) segs.push([prev, "0x" + (BASE + st).toString(16), "0x" + (BASE + o).toString(16), (o - st)]); prev = k; st = o; }
}
segs.push([prev, "0x" + (BASE + st).toString(16), "0x" + (BASE + b.length).toString(16), (b.length - st)]);
out.extraSegMap = segs;

// 3) 全局平移测试：在若干 shift 下 16 字节块相同比例
const shifts = [0, 0x100, 0x400, 0x1000, 0x2000, 0x10000, 0x20000, 0x40000, 0x100000, -0x400, -0x1000, -0x10000, -0x100000];
out.shiftTest = shifts.map((s) => {
  let same = 0, tot = 0;
  const lo = Math.max(0, -s), hi = Math.min(cut, b.length - s);
  for (let o = lo; o + 16 <= hi; o += 16) { tot++; if (a.compare(b, o + s, o + s + 16, o, o + 16) === 0) same++; }
  return { shift: "0x" + s.toString(16), tot, same, pct: +(100 * same / tot).toFixed(1) };
});

// 4) A 与 B 的"相同 16 字节块"在 B 中的分布（按 1 MiB 分桶）
const same16PerMiB = new Array(17).fill(0), totPerMiB = new Array(17).fill(0);
for (let o = 0; o + 16 <= cut; o += 16) {
  const mi = Math.min(16, o >> 20); totPerMiB[mi]++;
  if (a.compare(b, o, o + 16, o, o + 16) === 0) same16PerMiB[mi]++;
}
out.same16PerMiB = same16PerMiB.map((n, i) => ({ MiB: i, tot: totPerMiB[i], same: n, pct: +(100 * n / totPerMiB[i]).toFixed(1) }));

// 5) 类名首次出现偏移的差值（同名类在 A/B 的偏移差）
const CLS_RE = /C[A-Z][A-Za-z0-9_]{2,34}(Driver|Manager|Service|Factory|Control|Info|Data|Base|Task|Handler)/g;
function clsPos(buf) { const t = buf.toString("latin1"); const m = new Map(); CLS_RE.lastIndex = 0; let x; while ((x = CLS_RE.exec(t)) !== null) if (!m.has(x[0])) m.set(x[0], x.index); return m; }
const ca = clsPos(a), cb = clsPos(b);
const deltas = [...ca.keys()].filter((k) => cb.has(k)).map((k) => cb.get(k) - ca.get(k)).sort((x, y) => x - y);
const med = deltas[Math.floor(deltas.length / 2)];
out.clsOffsetDelta = { n: deltas.length, min: "0x" + deltas[0].toString(16), median: "0x" + med.toString(16), max: "0x" + deltas[deltas.length - 1].toString(16) };

fs.writeFileSync("_analysis/s3_sets5.json", JSON.stringify(out, null, 1));
console.log(JSON.stringify(out, null, 1));
