// s2_surface.mjs — 深度测量：K-3 II 固件外设需求面
// 用法: node _analysis/s2_surface.mjs _research/k3ii_decoded.bin 0x02000000
import fs from "node:fs";

const IMG = process.argv[2] || "_research/k3ii_decoded.bin";
const BASE = parseInt(process.argv[3] || "0x02000000", 16);
const b = fs.readFileSync(IMG);
const N = b.length;
const HEX = (v) => "0x" + (v >>> 0).toString(16).padStart(8, "0");
const va = (o) => BASE + o;
const IMG_LO = BASE, IMG_HI = BASE + N;

const isMMIO = (v) =>
  (v >= 0x20000000 && v <= 0x3FFFFFFF) ||
  (v >= 0xC0000000 && v <= 0xD0FFFFFF) ||
  (v >= 0xF0000000 && v <= 0xFFFFEFFF);
const looksASCII = (v) => { for (let i = 0; i < 32; i += 8) { const c = (v >>> i) & 0xff; if (c < 0x20 || c > 0x7e) return false; } return true; };
const looksRepeat = (v) => v === 0 || v === 0xFFFFFFFF || ((v & 0xFF) === ((v >>> 8) & 0xFF) && ((v >>> 8) & 0xFF) === ((v >>> 16) & 0xFF) && ((v >>> 16) & 0xFF) === (v >>> 24));

// ---------- 常量定义 ----------
const BASELINE = [
  ["GPIO",       0xD0002000],
  ["DDR",        0x20050000],
  ["DDR-PHY",    0x20060000],
  ["SRAM",       0xC0000000],
  ["EXIU",       0xFFF6F000],
  ["USIO",       0x30080000],
  ["IPCU",       0xFFF50000],
];

// ---------- pass A: 对齐字全量计数 + 分页统计 ----------
const wordCount = new Map();          // value -> count
const pageStats = new Map();          // page -> {n, vals: Map}
let mmioHits = 0;
let alignedTotal = 0;
for (let o = 0; o + 4 <= N; o += 4) {
  const v = b.readUInt32LE(o);
  alignedTotal++;
  wordCount.set(v, (wordCount.get(v) || 0) + 1);
  if (v >= IMG_LO && v < IMG_HI) continue;
  if (!isMMIO(v)) continue;
  if (looksASCII(v)) continue;
  if (looksRepeat(v)) continue;
  if ((v & 3) !== 0) continue;
  mmioHits++;
  const pg = (v >>> 16) << 16;
  let e = pageStats.get(pg); if (!e) { e = { n: 0, vals: new Map() }; pageStats.set(pg, e); }
  e.n++; e.vals.set(v, (e.vals.get(v) || 0) + 1);
}

// ---------- pass B: ARM MOVW/MOVT 立即数配对 (=真正"在代码里物化 32 位地址") ----------
// MOVW: cond 0011 0000 imm4 Rd imm12 ; MOVT: cond 0011 0100 imm4 Rd imm12
const movwTbl = new Map();   // value -> {n, offs:[]}
let movwPairs = 0, movwRawSeen = 0, movwPairsMMIO = 0;
for (let o = 0; o + 8 <= N; o += 4) {
  const w1 = b.readUInt32LE(o);
  if ((w1 & 0x0FF00000) !== 0x03000000) continue;
  movwRawSeen++;
  const rd1 = (w1 >>> 12) & 0xF;
  const lo = (((w1 >>> 16) & 0xF) << 12) | (w1 & 0xFFF);
  for (let k = 1; k <= 6; k++) {
    const o2 = o + 4 * k;
    if (o2 + 4 > N) break;
    const w2 = b.readUInt32LE(o2);
    if ((w2 & 0x0FF00000) !== 0x03400000) continue;
    if (((w2 >>> 12) & 0xF) !== rd1) continue;
    const hi = (((w2 >>> 16) & 0xF) << 12) | (w2 & 0xFFF);
    const val = ((hi << 16) | lo) >>> 0;
    movwPairs++;
    if (!(val >= IMG_LO && val < IMG_HI) && isMMIO(val) && (val & 3) === 0) {
      movwPairsMMIO++;
      let e = movwTbl.get(val); if (!e) { e = { n: 0, offs: [] }; movwTbl.set(val, e); }
      e.n++; if (e.offs.length < 8) e.offs.push(o);
    }
    break;
  }
}
// MOVT 之后跟 MOVW（较少见顺序）
let movtFirst = 0;
for (let o = 0; o + 8 <= N; o += 4) {
  const w1 = b.readUInt32LE(o);
  if ((w1 & 0x0FF00000) !== 0x03400000) continue;
  const rd1 = (w1 >>> 12) & 0xF;
  for (let k = 1; k <= 4; k++) {
    const o2 = o + 4 * k; if (o2 + 4 > N) break;
    const w2 = b.readUInt32LE(o2);
    if ((w2 & 0x0FF00000) !== 0x03000000) continue;
    if (((w2 >>> 12) & 0xF) === rd1) { movtFirst++; break; }
  }
}

// ---------- pass C: Thumb-2 MOVW/MOVT 相邻半字对 ----------
const thumbTbl = new Map();
let thumbPairs = 0;
for (let o = 0; o + 8 <= N; o += 2) {
  const h1 = b.readUInt16LE(o), h2 = b.readUInt16LE(o + 2);
  const isMovw = ((h1 & 0xFBF0) === 0xF240 || (h1 & 0xFBF0) === 0xF640);
  const isMovt = ((h1 & 0xFBF0) === 0xF2C0 || (h1 & 0xFBF0) === 0xF6C0);
  if (!isMovw) continue;
  const rd = h2 & 0xF;
  // 期望紧随其后的 MOVT 同 Rd
  const g1 = b.readUInt16LE(o + 4), g2 = b.readUInt16LE(o + 6);
  const tIsMovt = ((g1 & 0xFBF0) === 0xF2C0 || (g1 & 0xFBF0) === 0xF6C0);
  if (!tIsMovt || (g2 & 0xF) !== rd) continue;
  const imm16 = (a, c) => (((a & 0xF) << 12) | (((a >>> 10) & 1) << 11) | (((c >>> 12) & 7) << 8) | (c & 0xFF));
  const lo = imm16(h1, h2), hi = imm16(g1, g2);
  const val = ((hi << 16) | lo) >>> 0;
  thumbPairs++;
  if (!(val >= IMG_LO && val < IMG_HI) && isMMIO(val) && (val & 3) === 0) {
    let e = thumbTbl.get(val); if (!e) { e = { n: 0, offs: [] }; thumbTbl.set(val, e); }
    e.n++; if (e.offs.length < 8) e.offs.push(o);
  }
}

// ---------- 输出: 概况 ----------
const P = (s) => console.log(s);
P("### 0. 概况");
P(" file=" + IMG + "  size=" + N + "  base=" + HEX(BASE) + "  对齐字数=" + alignedTotal);
P(" MMIO 候选命中(同 census 规则) = " + mmioHits + "  涉及 64KiB 页 = " + pageStats.size + " / 可能的 0x2000_0000-0x3FFF_FFFF 等三区共 " + (512 + 272 + 256) + "MiB");
P(" ARM MOVW 指令出现 = " + movwRawSeen + "  MOVW/MOVT 配对 = " + movwPairs + "  其中落到 MMIO 的 = " + movwPairsMMIO);
P(" Thumb2 MOVW+MOVT 紧邻配对 = " + thumbPairs + "  落在 MMIO = " + [...thumbTbl.values()].reduce((a, e) => a + e.n, 0));
P("");

// ---------- 输出: 基线地址直查 ----------
P("### 1. 基线地址直查（4 字节 LE 精确字面量）");
P("  名称        地址        精确字面量次数   同页(高16位)值总数   首个文件偏移");
for (const [nm, a] of BASELINE) {
  const exact = wordCount.get(a) >>> 0;
  let pageVals = 0, firstOff = -1;
  for (const [v, c] of wordCount) {
    if (((v >>> 16) << 16) === ((a >>> 16) << 16)) pageVals += c;
  }
  for (let o = 0; o + 4 <= N; o += 4) { if (b.readUInt32LE(o) === a) { firstOff = o; break; } }
  const mv = movwTbl.get(a);
  const tv = thumbTbl.get(a);
  P("  " + nm.padEnd(12) + HEX(a) + "  " + String(exact).padStart(5) + "            " + String(pageVals).padStart(6) + "              " + (firstOff < 0 ? "-" : "0x" + firstOff.toString(16)) +
    "   movw/movt=" + (mv ? mv.n : 0) + "  thumb2=" + (tv ? tv.n : 0));
}
P("");

// ---------- 输出: top-40 页（含代码物化计数） ----------
const ranked = [...pageStats.entries()].filter(([, e]) => e.n >= 6).sort((a, c) => c[1].n - a[1].n);
P("### 2. MMIO 候选页 top-40（附：该页内被 MOVW/MOVT 在代码中物化的命中数）");
P("  rank  page        hits  distinct  movwMaterialized  top3(value xcount)");
const movPage = new Map();
for (const [v, e] of movwTbl) { const pg = (v >>> 16) << 16; movPage.set(pg, (movPage.get(pg) || 0) + e.n); }
ranked.slice(0, 40).forEach(([pg, e], i) => {
  const top = [...e.vals.entries()].sort((x, y) => y[1] - x[1]).slice(0, 3).map(([v, c]) => HEX(v) + "x" + c).join(" ");
  P("  " + String(i + 1).padStart(3) + "   " + HEX(pg) + "  " + String(e.n).padStart(5) + "  " + String(e.vals.size).padStart(7) + "  " + String(movPage.get(pg) || 0).padStart(15) + "  " + top);
});
P("  [页数] >=6: " + ranked.length + "  >=20: " + ranked.filter(([, e]) => e.n >= 20).length + "  >=100: " + ranked.filter(([, e]) => e.n >= 100).length);

// ---------- 输出: 纯代码证据排名 ----------
P("");
P("### 3. 按【代码中物化(MOVW/MOVT)】排序的页（更可信的外设证据）");
const codeRanked = [...movPage.entries()].sort((a, c) => c[1] - a[1]).slice(0, 25);
for (const [pg, n] of codeRanked) P("  " + HEX(pg) + "  movw=" + n);

// ---------- 输出: 值 -> 上下文样本（判断表 vs 代码） ----------
P("");
P("### 4. 判别样本：特定位值出现的上下文（-8..+8 字节窗口，看是否为重复记录/表）");
function ctx(o) {
  const s = Math.max(0, o - 8), e = Math.min(N, o + 12);
  let h = "";
  for (let i = s; i < e; i++) h += b[i].toString(16).padStart(2, "0") + (i + 1 === o + 4 ? "|" : " ");
  return h;
}
function modalCtxShare(val) {
  const offs = [];
  for (let o = 0; o + 4 <= N; o += 4) if (b.readUInt32LE(o) === val) { offs.push(o); if (offs.length > 4000) break; }
  const m = new Map();
  for (const o of offs) { const s = Math.max(0, o - 8), e = Math.min(N, o + 12); let k = ""; for (let i = s; i < e; i++) k += String.fromCharCode(b[i]); m.set(k, (m.get(k) || 0) + 1); }
  let best = 0, bk = ""; for (const [k, c] of m) if (c > best) { best = c; bk = k; }
  return { total: offs.length, modal: best, pct: offs.length ? (100 * best / offs.length).toFixed(1) : "0" };
}
const probes = [];
for (const [pg, e] of ranked.slice(0, 12)) {
  for (const [v, c] of [...e.vals.entries()].sort((x, y) => y[1] - x[1]).slice(0, 1)) probes.push([pg, v]);
}
for (const [pg, v] of probes) {
  const m = modalCtxShare(v);
  let fo = -1; for (let o = 0; o + 4 <= N; o += 4) if (b.readUInt32LE(o) === v) { fo = o; break; }
  P("  " + HEX(v) + " page=" + HEX(pg) + " occ=" + m.total + " 相同16字节上下文=" + m.modal + " (" + m.pct + "%)  @0x" + fo.toString(16) + "  " + ctx(fo));
}

// ---------- 输出: 关键字 ----------
const KW = ["LCD","LCDC","DST","VGlite","vg_lite","OpenVG","panel","backlight","BackLight","Menu","MENU","Button","ElectronicDial","Switch","KeyCode","GUI","Win","Frame","Win_","wind","Blend","Display","DISPLAY"];
P("");
P("### 5. 关键字命中（ASCII 连续命中，含上下文样本）");
const printable = (s, e) => { let r = ""; for (let i = Math.max(0, s); i < Math.min(N, e); i++) { const c = b[i]; r += (c >= 0x20 && c < 0x7f) ? String.fromCharCode(c) : "."; } return r; };
const kwReport = {};
for (const k of KW) {
  const offs = [];
  let i = 0;
  while ((i = b.indexOf(k, i)) >= 0) { offs.push(i); i += 1; if (offs.length >= 5000) break; }
  let nonOverlap = 0; i = 0;
  while ((i = b.indexOf(k, i)) >= 0) { nonOverlap++; i += k.length; }
  kwReport[k] = { occ: offs.length, nonOverlap };
  if (!offs.length) { P("  " + k.padEnd(15) + " 0"); continue; }
  P("  " + k.padEnd(15) + " occ=" + String(offs.length).padStart(4) + " 非重叠=" + String(nonOverlap).padStart(4) + "  distinct_offsets_kept=" + offs.length);
  const picks = offs.length <= 3 ? offs : [offs[0], offs[(offs.length / 2) | 0], offs[offs.length - 1]];
  for (const o of picks) P("      @0x" + o.toString(16).padStart(7, "0") + " (" + HEX(va(o)) + ")  \"" + printable(o - 24, o + 48) + "\"");
}
fs.writeFileSync("_analysis/s2_kw.json", JSON.stringify(kwReport, null, 1));

// ---------- 输出: 复位向量/头部 ----------
P("");
P("### 6. 镜像头部 0x000..0x2FF（LE 字 + ASCII）");
for (let o = 0; o < 0x300; o += 16) {
  let ws = ""; for (let k = 0; k < 16; k += 4) ws += HEX(b.readUInt32LE(o + k)).slice(2) + " ";
  P("  " + o.toString(16).padStart(3, "0") + ": " + ws.padEnd(40) + " |" + printable(o, o + 16) + "|");
}

// ---------- 输出: 自引用 ----------
const selfRef = wordCount.get(BASE) >>> 0;
P("");
P("### 7. 镜像基址自引用 0x02000000 出现 " + selfRef + " 次");

// ---------- 输出: T-Kernel / 启动相关字符串 ----------
P("");
P("### 8. 启动/RTOS 相关字符串抽样");
const PROBE = ["T-Kernel","TMon","tk_","knl_","sys_","Init","init","BOOT","Boot","boot","loader","Loader","1DLOADER","ExtCSD","ExtCSD","eMMC","clock","Clock","PLL","pll"];
const seen = new Set();
for (const k of PROBE) {
  let i = 0, n = 0, samples = [];
  while ((i = b.indexOf(k, i)) >= 0 && n < 4000) { n++; if (samples.length < 2 && !seen.has(k + i)) { seen.add(k + i); samples.push(i); } i += 1; }
  if (n) P("  " + k.padEnd(12) + " " + String(n).padStart(4) + "   " + samples.map(o => "\"" + printable(o - 12, o + 44) + "\"").join("  "));
}
