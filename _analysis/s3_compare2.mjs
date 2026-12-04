
import fs from "node:fs";
import crypto from "node:crypto";
const a = fs.readFileSync("_research/k3ii_decoded.bin");
const b = fs.readFileSync("_research/p645z_decoded.bin");
const BASE = 0x02000000, cut = a.length;

const out = {};
// ---------- 1. 额外 16 MiB 的字节直方图 + 64KiB 分类
const extra = b.subarray(cut);
const hist = new Array(256).fill(0);
for (let i = 0; i < extra.length; i++) hist[extra[i]]++;
out.extraHistTop = hist.map((n, v) => [v, n]).filter(([, n]) => n).sort((x, y) => y[1] - x[1]).slice(0, 8)
  .map(([v, n]) => ["0x" + v.toString(16).padStart(2, "0"), n, +(100 * n / extra.length).toFixed(2)]);
out.extraDistinctBytes = hist.filter((n) => n > 0).length;

const B64 = 1 << 16;
const cls = { all00: 0, allFF: 0, mixed: 0 };
const mixedList = [];
for (let o = 0; o + B64 <= extra.length; o += B64) {
  const s = extra.subarray(o, o + B64);
  let z = 0, f = 0;
  for (let i = 0; i < s.length; i++) { if (s[i] === 0) z++; else if (s[i] === 255) f++; }
  if (z === s.length) cls.all00++;
  else if (f === s.length) cls.allFF++;
  else { cls.mixed++; mixedList.push(["0x" + (cut + o).toString(16), z, f, s.length - z - f]); }
}
out.extraBlockClass = { total64k: Math.floor(extra.length / B64), ...cls };
out.extraMixedSample = mixedList.slice(0, 12);
out.extraMixedTotal = mixedList.length;

// 尾部 0xF000（61440）区
const TAIL = 61440;
const tailA = a.subarray(a.length - TAIL), tailB = b.subarray(b.length - TAIL);
let tailSame = 0; for (let i = 0; i < TAIL; i++) if (tailA[i] === tailB[i]) tailSame++;
out.tail = { len: TAIL, identicalBytes: tailSame, identicalPct: +(100 * tailSame / TAIL).toFixed(1),
  aEntropy: null, bEntropy: null };
{
  const ent = (x) => { const c = new Array(256).fill(0); for (const v of x) c[v]++; let h = 0; for (const n of c) if (n) { const p = n / x.length; h -= p * Math.log2(p); } return +h.toFixed(3); };
  out.tail.aEntropy = ent(tailA); out.tail.bEntropy = ent(tailB);
}

// ---------- 2. 重叠区逐尺度相同比例
const ov = Math.min(a.length, b.length);
let sameByte = 0, sameWord = 0, same16 = 0, same32 = 0;
for (let i = 0; i < ov; i++) if (a[i] === b[i]) sameByte++;
for (let o = 0; o + 4 <= ov; o += 4) if (a.readUInt32LE(o) === b.readUInt32LE(o)) sameWord++;
for (let o = 0; o + 16 <= ov; o += 16) if (a.compare(b, o, o + 16, o, o + 16) === 0) same16++;
for (let o = 0; o + 32 <= ov; o += 32) if (a.compare(b, o, o + 32, o, o + 32) === 0) same32++;
out.alignedSame = {
  overlapBytes: ov,
  bytePct: +(100 * sameByte / ov).toFixed(1),
  wordTotal: Math.floor(ov / 4), wordSame: sameWord, wordPct: +(100 * sameWord / Math.floor(ov / 4)).toFixed(1),
  blk16Total: Math.floor(ov / 16), blk16Same: same16, blk16Pct: +(100 * same16 / Math.floor(ov / 16)).toFixed(1),
  blk32Total: Math.floor(ov / 32), blk32Same: same32, blk32Pct: +(100 * same32 / Math.floor(ov / 32)).toFixed(1),
};

// ---------- 3. 16 字节块"内容复用"（B 的块是否在 A 中任何位置出现过）
const h16 = (buf, o) => crypto.createHash("sha1").update(buf.subarray(o, o + 16)).digest("hex");
const setA = new Set();
for (let o = 0; o + 16 <= a.length; o += 16) setA.add(h16(a, o));
let reuse = 0, totalB = 0;
for (let o = 0; o + 16 <= cut; o += 16) { totalB++; if (setA.has(h16(b, o))) reuse++; }
out.reuse16 = { aBlocks: setA.size, bBlocksFirst16MiB: totalB, reused: reuse, reusePct: +(100 * reuse / totalB).toFixed(1) };
// 同样口径反向：A 的块在 B 前 16 MiB 出现率
const setB = new Set();
for (let o = 0; o + 16 <= cut; o += 16) setB.add(h16(b, o));
let reuseA = 0, totalA = 0;
for (let o = 0; o + 16 <= a.length; o += 16) { totalA++; if (setB.has(h16(a, o))) reuseA++; }
out.reuse16Rev = { aBlocks: totalA, reusedInB: reuseA, pct: +(100 * reuseA / totalA).toFixed(1) };

// ---------- 4. MMIO 命中覆盖度（含 <20 的尾页）
const isMMIO = (v) => (v >= 0x20000000 && v <= 0x3FFFFFFF) || (v >= 0xC0000000 && v <= 0xD0FFFFFF) || (v >= 0xF0000000 && v <= 0xFFFFEFFF);
const looksASCII = (v) => { for (let i = 0; i < 32; i += 8) { const c = (v >>> i) & 0xff; if (c < 0x20 || c > 0x7e) return false; } return true; };
const looksRepeat = (v) => v === 0 || v === 0xFFFFFFFF || ((v & 0xFF) === ((v >>> 8) & 0xFF) && ((v >>> 8) & 0xFF) === ((v >>> 16) & 0xFF) && ((v >>> 16) & 0xFF) === ((v >>> 24) & 0xFF));
function pages(buf) {
  const lo = BASE, hi = BASE + buf.length, m = new Map(); let tot = 0;
  for (let o = 0; o + 4 <= buf.length; o += 4) {
    const v = buf.readUInt32LE(o);
    if (v >= lo && v < hi) continue;
    if (!isMMIO(v) || looksASCII(v) || looksRepeat(v) || (v & 3) !== 0) continue;
    const p = (((v >>> 16) << 16) >>> 0); m.set(p, (m.get(p) || 0) + 1); tot++;
  }
  return { m, tot };
}
const PA = pages(a), PB = pages(b);
const s20A = new Set([...PA.m].filter(([, n]) => n >= 20).map(([p]) => p));
const s20B = new Set([...PB.m].filter(([, n]) => n >= 20).map(([p]) => p));
const shared = [...s20B].filter((p) => s20A.has(p));
let bHitsShared = 0, bHitsOnSharedAll = 0;
for (const p of shared) bHitsShared += PB.m.get(p) || 0;
const sharedSet = new Set(shared);
for (let o = 0; o + 4 <= b.length; o += 4) { /* 不做逐字重扫，用 PB 汇总代替 */ break; }
out.mmioCover = {
  bTotalHits: PB.tot, aTotalHits: PA.tot,
  bHitsOnShared20Pages: bHitsShared,
  bPctOnShared: +(100 * bHitsShared / PB.tot).toFixed(1),
  // 反向
  aHitsOnShared20Pages: [...shared].reduce((s, p) => s + (PA.m.get(p) || 0), 0),
  aPctOnShared: +(100 * [...shared].reduce((s, p) => s + (PA.m.get(p) || 0), 0) / PA.tot).toFixed(1),
};
// Spearman：共享页上两侧命中数排序一致性
const pairs = shared.map((p) => [PA.m.get(p), PB.m.get(p)]);
const rank = (arr) => { const idx = arr.map((v, i) => [v, i]).sort((x, y) => x[0] - y[0]); const r = new Array(arr.length); let i = 0; while (i < idx.length) { let j = i; while (j + 1 < idx.length && idx[j + 1][0] === idx[i][0]) j++; const avg = (i + j) / 2 + 1; for (let k = i; k <= j; k++) r[idx[k][1]] = avg; i = j + 1; } return r; };
const rx = rank(pairs.map((p) => p[0])), ry = rank(pairs.map((p) => p[1]));
const n = pairs.length;
let d2 = 0; for (let i = 0; i < n; i++) d2 += (rx[i] - ry[i]) ** 2;
out.spearman = { n, rho: +(1 - (6 * d2) / (n * (n * n - 1))).toFixed(3) };

// ---------- 5. 大段 0/0xFF 区在两侧的分布（布局指纹）
function runs(buf) {
  const segs = []; let st = 0, cur = -1;
  const kind = (v) => (v === 0 ? 0 : v === 255 ? 255 : -1);
  for (let i = 0; i <= buf.length; i++) {
    const k = i < buf.length ? kind(buf[i]) : -2;
    if (k !== cur) { if (cur === 0 || cur === 255) { if (i - st >= 4096) segs.push([st, i - st, cur]); } st = i; cur = k; }
  }
  return segs;
}
out.padRunsA = runs(a).slice(0, 12);
out.padRunsB = runs(b).slice(0, 20);
out.padRunsACount = runs(a).length; out.padRunsBCount = runs(b).length;

fs.writeFileSync("_analysis/s3_sets2.json", JSON.stringify(out, null, 1));
console.log(JSON.stringify(out, null, 1));
