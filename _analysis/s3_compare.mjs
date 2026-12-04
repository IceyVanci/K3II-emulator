
// s3_compare.mjs — 显式集合对比 K-3 II vs 645Z（复刻 census.mjs 的提取规则）
import fs from "node:fs";

const A_PATH = "_research/k3ii_decoded.bin";
const B_PATH = "_research/p645z_decoded.bin";
const BASE = 0x02000000;
const a = fs.readFileSync(A_PATH), b = fs.readFileSync(B_PATH);

const isMMIO = (v) =>
  (v >= 0x20000000 && v <= 0x3FFFFFFF) ||
  (v >= 0xC0000000 && v <= 0xD0FFFFFF) ||
  (v >= 0xF0000000 && v <= 0xFFFFEFFF);
const looksASCII = (v) => { for (let i = 0; i < 32; i += 8) { const c = (v >>> i) & 0xff; if (c < 0x20 || c > 0x7e) return false; } return true; };
const looksRepeat = (v) => v === 0 || v === 0xFFFFFFFF || ((v & 0xFF) === ((v >>> 8) & 0xFF) && ((v >>> 8) & 0xFF) === ((v >>> 16) & 0xFF) && ((v >>> 16) & 0xFF) === ((v >>> 24) & 0xFF));

function mmioPages(buf) {
  const imgLo = BASE, imgHi = BASE + buf.length;
  const pages = new Map();
  let total = 0;
  for (let o = 0; o + 4 <= buf.length; o += 4) {
    const v = buf.readUInt32LE(o);
    if (v >= imgLo && v < imgHi) continue;
    if (!isMMIO(v)) continue;
    if (looksASCII(v)) continue;
    if (looksRepeat(v)) continue;
    if ((v & 3) !== 0) continue;
    const pg = (((v >>> 16) << 16) >>> 0);
    pages.set(pg, (pages.get(pg) || 0) + 1);
    total++;
  }
  return { pages, total };
}

const CLS_RE = /C[A-Z][A-Za-z0-9_]{2,34}(Driver|Manager|Service|Factory|Control|Info|Data|Base|Task|Handler)/g;
function classes(buf) {
  const text = buf.toString("latin1");
  const m = new Map();
  let x;
  while ((x = CLS_RE.exec(text)) !== null) {
    const name = x[0];
    let e = m.get(name); if (!e) { e = { n: 0, first: x.index }; m.set(name, e); }
    e.n++; if (x.index < e.first) e.first = x.index;
  }
  return m;
}

function strings16(buf) {
  const set = new Map(); // str -> count
  let i = 0, st = -1;
  for (let p = 0; p <= buf.length; p++) {
    const c = p < buf.length ? buf[p] : 0;
    const pr = c >= 0x20 && c < 0x7f;
    if (pr) { if (st < 0) st = p; }
    else { if (st >= 0) { const len = p - st; if (len >= 16) { const s = buf.toString("latin1", st, p); set.set(s, (set.get(s) || 0) + 1); } st = -1; } }
  }
  return set;
}

function entropy(x) { const c = new Array(256).fill(0); for (let i = 0; i < x.length; i++) c[x[i]]++; let h = 0; for (const n of c) if (n) { const p = n / x.length; h -= p * Math.log2(p); } return h; }

const res = { meta: {} };
res.meta.sizeA = a.length; res.meta.sizeB = b.length; res.meta.delta = b.length - a.length;
res.meta.deltaHex = (b.length - a.length).toString(16);
res.meta.entropyA = +entropy(a).toFixed(3);
res.meta.entropyB = +entropy(b).toFixed(3);

// ---- (a) MMIO pages
const A = mmioPages(a), B = mmioPages(b);
const pA20 = new Set([...A.pages].filter(([, n]) => n >= 20).map(([p]) => p));
const pB20 = new Set([...B.pages].filter(([, n]) => n >= 20).map(([p]) => p));
const inter20 = [...pA20].filter((p) => pB20.has(p));
const onlyA20 = [...pA20].filter((p) => !pB20.has(p));
const onlyB20 = [...pB20].filter((p) => !pA20.has(p));
const sumHits = (S, M) => [...S].reduce((s, p) => s + (M.get(p) || 0), 0);
res.mmio = {
  totalPagesA: A.pages.size, totalHitsA: A.total,
  totalPagesB: B.pages.size, totalHitsB: B.total,
  ge20_A: pA20.size, ge20_B: pB20.size,
  ge20_inter: inter20.length,
  ge20_onlyA: onlyA20.length, ge20_onlyB: onlyB20.length,
  jaccard_ge20: +(inter20.length / (pA20.size + pB20.size - inter20.length)).toFixed(4),
  containment_A: +(inter20.length / pA20.size).toFixed(4),
  hits_ge20_A: sumHits(pA20, A.pages), hits_ge20_B: sumHits(pB20, B.pages), hits_ge20_inter: sumHits(new Set(inter20), A.pages),
  onlyA20_top: onlyA20.sort((x, y) => (A.pages.get(y) || 0) - (A.pages.get(x) || 0)).slice(0, 15).map((p) => ["0x" + p.toString(16), A.pages.get(p)]),
  onlyB20_top: onlyB20.sort((x, y) => (B.pages.get(y) || 0) - (B.pages.get(x) || 0)).slice(0, 15).map((p) => ["0x" + p.toString(16), B.pages.get(p)]),
  // 重心是否漂移：命中数之比
  ratio_top10: [...pA20].sort((x,y)=>(A.pages.get(y)||0)-(A.pages.get(x)||0)).slice(0,10).map(p=>["0x"+p.toString(16), A.pages.get(p)||0, B.pages.get(p)||0]),
};

// ---- (b) class names
const cA = classes(a), cB = classes(b);
const sA = new Set(cA.keys()), sB = new Set(cB.keys());
const cInter = [...sA].filter((k) => sB.has(k));
const cOnlyA = [...sA].filter((k) => !sB.has(k));
const cOnlyB = [...sB].filter((k) => !sA.has(k));
res.cls = {
  uniqA: sA.size, uniqB: sB.size, inter: cInter.length,
  onlyA: cOnlyA.length, onlyB: cOnlyB.length,
  jaccard: +(cInter.length / (sA.size + sB.size - cInter.length)).toFixed(4),
  containment_A: +(cInter.length / sA.size).toFixed(4),
  onlyA_list: cOnlyA.sort(), onlyB_list: cOnlyB.sort(),
  drivers_onlyA: cOnlyA.filter((k) => /Driver$/.test(k)),
  drivers_onlyB: cOnlyB.filter((k) => /Driver$/.test(k)),
  driversA: [...sA].filter((k) => /Driver$/.test(k)).length,
  driversB: [...sB].filter((k) => /Driver$/.test(k)).length,
};

// ---- (c) printable strings >=16
const tA = strings16(a), tB = strings16(b);
const kA = new Set(tA.keys()), kB = new Set(tB.keys());
const tInter = [...kA].filter((k) => kB.has(k));
const bytesOf = (S, M) => [...S].reduce((s, k) => s + k.length * (M.get(k) || 0), 0);
res.str = {
  uniqA: kA.size, uniqB: kB.size, inter: tInter.length,
  onlyA: kA.size - tInter.length, onlyB: kB.size - tInter.length,
  jaccard: +(tInter.length / (kA.size + kB.size - tInter.length)).toFixed(4),
  containmentA: +(tInter.length / kA.size).toFixed(4),
  containmentB: +(tInter.length / kB.size).toFixed(4),
  bytes_uniqA: bytesOf(kA, tA), bytes_uniqB: bytesOf(kB, tB), bytes_inter: bytesOf(new Set(tInter), tA),
  // 长串（>=64）的更严格口径
  len64: (() => { const f = new Set([...kA].filter((s) => s.length >= 64)), g = new Set([...kB].filter((s) => s.length >= 64));
    const it = [...f].filter((s) => g.has(s)); return { A: f.size, B: g.size, inter: it.length, containmentA: +(it.length / Math.max(1, f.size)).toFixed(4) }; })(),
};

// ---- 逐 1 MiB 熵 & 逐块相同字节比例（前 16 MiB 重叠区）
const MiB = 1 << 20;
const nChunks = Math.ceil(Math.max(a.length, b.length) / MiB);
res.entropyProfile = [];
for (let i = 0; i < nChunks; i++) {
  const sa = a.subarray(i * MiB, Math.min((i + 1) * MiB, a.length));
  const sb = b.subarray(i * MiB, Math.min((i + 1) * MiB, b.length));
  const row = { MiB: i, lenA: sa.length, lenB: sb.length,
    hA: sa.length ? +entropy(sa).toFixed(2) : null,
    hB: sb.length ? +entropy(sb).toFixed(2) : null };
  if (sa.length && sb.length) {
    let same = 0; const n = Math.min(sa.length, sb.length);
    for (let j = 0; j < n; j++) if (sa[j] === sb[j]) same++;
    row.samePct = +(100 * same / n).toFixed(1);
    let zA = 0, zB = 0;
    for (let j = 0; j < n; j++) { if (sa[j] === 0) zA++; if (sb[j] === 0) zB++; }
    row.zeroA = +(100 * zA / n).toFixed(1); row.zeroB = +(100 * zB / n).toFixed(1);
  } else if (sb.length) {
    let zB = 0; for (let j = 0; j < sb.length; j++) if (sb[j] === 0) zB++;
    row.zeroB = +(100 * zB / sb.length).toFixed(1);
  }
  res.entropyProfile.push(row);
}

// ---- 645Z 中类名首次出现的分布（前/后 16 MiB）
const cut = a.length;
let clsBelow = 0, clsAbove = 0, clsBoth = 0;
const aboveOnly = [];
for (const [k, e] of cB) {
  const below = e.first < cut;
  if (below && e.n > 0) clsBelow++;
  // 判断是否有出现落在 >=cut 的区域：重扫一次该串位置
}
const btext = b.toString("latin1");
for (const [k, e] of cB) {
  const p = btext.indexOf(k);
  const anyBelow = p >= 0 && p < cut;
  const last = btext.lastIndexOf(k);
  const anyAbove = last >= cut;
  if (anyBelow && anyAbove) clsBoth++;
  else if (anyBelow) clsBelow++;
  else if (anyAbove) { clsAbove++; aboveOnly.push([k, last]); }
}
res.clsRegion = { distinctInsideFirst16MiB: clsBelow, distinctOnlyAfter16MiB: clsAbove, spanningBoth: clsBoth, aboveOnlySample: aboveOnly.slice(0, 20) };

// ---- 645Z 额外 16 MiB 的性质
const extra = b.subarray(cut);
let eZero = 0, ePrint = 0; for (let i = 0; i < extra.length; i++) { if (extra[i] === 0) eZero++; if (extra[i] >= 0x20 && extra[i] < 0x7f) ePrint++; }
// 额外区里出现、且整个前 16 MiB 里从未出现的长串
const tAall = strings16(a);
const tExtra = strings16(extra);
const extraNew = [...tExtra.keys()].filter((s) => !tAall.has(s));
res.extra = {
  bytes: extra.length, entropy: +entropy(extra).toFixed(3),
  zeroPct: +(100 * eZero / extra.length).toFixed(1),
  printPct: +(100 * ePrint / extra.length).toFixed(1),
  strings16_uniq_in_extra: tExtra.size,
  strings16_in_extra_absent_from_first16MiB: extraNew.length,
  extraNewSample: extraNew.sort((x, y) => y.length - x.length).slice(0, 12),
  // 额外区里出现的类名
  classesInExtra: [...new Set((() => { const s = extra.toString("latin1"); const o = []; CLS_RE.lastIndex = 0; let z; while ((z = CLS_RE.exec(s)) !== null) o.push(z[0]); return o; })())].sort(),
};

// ---- 全镜像 64 KiB 块重复检测（645Z 内是否有整块复制）
const B64 = 1 << 16;
const hashes = new Map();
for (let o = 0; o + B64 <= b.length; o += B64) {
  const h = (await import("node:crypto")).createHash("sha1").update(b.subarray(o, o + B64)).digest("hex");
  let arr = hashes.get(h); if (!arr) { arr = []; hashes.set(h, arr); } arr.push(o);
}
const dupBlocks = [...hashes.values()].filter((v) => v.length > 1);
res.dupBlocksB = { totalBlocks: Math.floor(b.length / B64), distinct: hashes.size, dupGroups: dupBlocks.length,
  dupSample: dupBlocks.slice(0, 10).map((v) => v.map((x) => "0x" + x.toString(16))) };

fs.writeFileSync("_analysis/s3_sets.json", JSON.stringify(res, null, 1));
console.log(JSON.stringify(res, null, 1));
