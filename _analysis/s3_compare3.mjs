
import fs from "node:fs";
const a = fs.readFileSync("_research/k3ii_decoded.bin");
const b = fs.readFileSync("_research/p645z_decoded.bin");
const BASE = 0x02000000;
const out = {};

const isMMIO = (v) => (v >= 0x20000000 && v <= 0x3FFFFFFF) || (v >= 0xC0000000 && v <= 0xD0FFFFFF) || (v >= 0xF0000000 && v <= 0xFFFFEFFF);
const looksASCII = (v) => { for (let i = 0; i < 32; i += 8) { const c = (v >>> i) & 0xff; if (c < 0x20 || c > 0x7e) return false; } return true; };
const looksRepeat = (v) => v === 0 || v === 0xFFFFFFFF || ((v & 0xFF) === ((v >>> 8) & 0xFF) && ((v >>> 8) & 0xFF) === ((v >>> 16) & 0xFF) && ((v >>> 16) & 0xFF) === ((v >>> 24) & 0xFF));
function vals(buf) {
  const lo = BASE, hi = BASE + buf.length; const s = new Set();
  for (let o = 0; o + 4 <= buf.length; o += 4) {
    const v = buf.readUInt32LE(o);
    if (v >= lo && v < hi) continue;
    if (!isMMIO(v) || looksASCII(v) || looksRepeat(v) || (v & 3) !== 0) continue;
    s.add(v);
  }
  return s;
}
const VA = vals(a), VB = vals(b);
const inter = [...VB].filter((v) => VA.has(v));
out.mmioValues = {
  distinctA: VA.size, distinctB: VB.size, inter: inter.length,
  onlyA: VA.size - inter.length, onlyB: VB.size - inter.length,
  jaccard: +(inter.length / (VA.size + VB.size - inter.length)).toFixed(4),
  containmentA: +(inter.length / VA.size).toFixed(4),
  containmentB: +(inter.length / VB.size).toFixed(4),
};
// 每个 top 页内部"精确地址集合"的重合
const top = [0x32340000, 0xd0080000, 0xcad00000, 0x2a030000, 0x34020000, 0x2a430000, 0x308f0000, 0xc8d00000, 0xd0a80000, 0x32010000];
function addrSet(buf, page) {
  const lo = BASE, hi = BASE + buf.length; const s = new Set();
  for (let o = 0; o + 4 <= buf.length; o += 4) {
    const v = buf.readUInt32LE(o);
    if (v >= lo && v < hi) continue;
    if (!isMMIO(v) || looksASCII(v) || looksRepeat(v) || (v & 3) !== 0) continue;
    if ((((v >>> 16) << 16) >>> 0) !== page) continue;
    s.add(v);
  }
  return s;
}
out.pageDetail = top.map((p) => {
  const sa = addrSet(a, p), sb = addrSet(b, p);
  const it = [...sb].filter((v) => sa.has(v));
  return { page: "0x" + p.toString(16), uniqA: sa.size, uniqB: sb.size, common: it.length,
    jaccard: +(it.length / (sa.size + sb.size - it.length)).toFixed(3),
    onlyB: [...sb].filter((v) => !sa.has(v)).slice(0, 6).map((v) => "0x" + v.toString(16)) };
});

// 关键字串集合（UI/菜单/按键相关），按"包含该 token 的 >=8 长串"集合比较
function strs(buf, min) {
  const s = new Set(); let st = -1;
  for (let p = 0; p <= buf.length; p++) {
    const c = p < buf.length ? buf[p] : 0; const pr = c >= 0x20 && c < 0x7f;
    if (pr) { if (st < 0) st = p; } else { if (st >= 0) { if (p - st >= min) s.add(buf.toString("latin1", st, p)); st = -1; } }
  }
  return s;
}
const SA = strs(a, 8), SB = strs(b, 8);
const TOK = ["MENU", "Menu", "Dial", "BUTTON", "Button", "KEY", "Key", "SWITCH", "Switch", "Shutter", "SHUTTER", "Lens", "LENS", "AF", "AE", "WB", "Play", "PLAY", "Rec", "REC", "Zoom", "ZOOM", "Info", "INFO", "Lcd", "LCD", "LED", "Batt", "Card", "USB", "PTP"];
out.tokenSets = TOK.map((t) => {
  const fa = [...SA].filter((s) => s.includes(t)), fb = [...SB].filter((s) => s.includes(t));
  const sa = new Set(fa), sb = new Set(fb);
  const it = [...sb].filter((s) => sa.has(s));
  return { tok: t, strA: sa.size, strB: sb.size, common: it.length,
    jac: (sa.size + sb.size - it.length) ? +(it.length / (sa.size + sb.size - it.length)).toFixed(3) : null,
    onlyB: [...sb].filter((s) => !sa.has(s)).slice(0, 5) };
});

// 单例类名的地址（base + 文件内偏移）
const CLS_RE = /C[A-Z][A-Za-z0-9_]{2,34}(Driver|Manager|Service|Factory|Control|Info|Data|Base|Task|Handler)/g;
function clsPos(buf) {
  const t = buf.toString("latin1"); const m = new Map(); CLS_RE.lastIndex = 0; let x;
  while ((x = CLS_RE.exec(t)) !== null) if (!m.has(x[0])) m.set(x[0], x.index);
  return m;
}
const ca = clsPos(a), cb = clsPos(b);
const onlyA = [...ca.keys()].filter((k) => !cb.has(k)).map((k) => [k, "0x" + (BASE + ca.get(k)).toString(16)]);
const onlyB = [...cb.keys()].filter((k) => !ca.has(k)).map((k) => [k, "0x" + (BASE + cb.get(k)).toString(16)]);
out.uniqClassPos = { onlyA, onlyB };

// 原始固件（未解码）16-32MiB 段性质
const RAW = "_research/645z_fw/fwdc224b.bin";
out.raw = null;
if (fs.existsSync(RAW)) {
  const r = fs.readFileSync(RAW);
  const seg = r.subarray(Math.min(0x2000000, r.length));
  const h = new Array(256).fill(0); for (const v of seg) h[v]++;
  const ent = (() => { let e = 0; for (const n of h) if (n) { const p = n / seg.length; e -= p * Math.log2(p); } return +e.toFixed(3); })();
  out.raw = { path: RAW, size: r.length, segStart: 0x2000000, segLen: seg.length, entropy: ent,
    top: h.map((n, v) => [v, n]).filter(([, n]) => n).sort((x, y) => y[1] - x[1]).slice(0, 4).map(([v, n]) => ["0x" + v.toString(16), n, +(100 * n / seg.length).toFixed(1)]) };
}
fs.writeFileSync("_analysis/s3_sets3.json", JSON.stringify(out, null, 1));
console.log(JSON.stringify(out, null, 1));
