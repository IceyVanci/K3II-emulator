// census.mjs — 固件镜像"外设需求"普查（统一尺子）
// 用法: node _analysis/census.mjs <image> [--base 0x02000000]
import fs from "node:fs";
import path from "node:path";

const argv = process.argv.slice(2);
const file = argv[0];
const bi = argv.indexOf("--base");
const BASE = bi >= 0 ? parseInt(argv[bi + 1], 16) : 0x02000000;
if (!file) { console.error("usage: node census.mjs <image> [--base 0x...]"); process.exit(2); }
const b = fs.readFileSync(file);
const imgLo = BASE, imgHi = BASE + b.length;
const pad = (s, n) => String(s).padEnd(n);
const padL = (s, n) => String(s).padStart(n);

// 候选 MMIO 窗口（Pentax 已知出现过的地址族 + 常规 SoC 外设区）
const isMMIO = (v) =>
  (v >= 0x20000000 && v <= 0x3FFFFFFF) ||
  (v >= 0xC0000000 && v <= 0xD0FFFFFF) ||
  (v >= 0xF0000000 && v <= 0xFFFFEFFF);
// 排除"把这 4 个字节当文本读也全是可打印字符"的值（字符串/表被误读成地址）
const looksASCII = (v) => {
  for (let i = 0; i < 32; i += 8) { const c = (v >>> i) & 0xff; if (c < 0x20 || c > 0x7e) return false; }
  return true;
};
const looksRepeat = (v) => v === 0 || v === 0xFFFFFFFF || (v & 0xFF) === ((v >>> 8) & 0xFF) && ((v >>> 8) & 0xFF) === ((v >>> 16) & 0xFF) && ((v >>> 16) & 0xFF) === ((v >>> 24) & 0xFF);

function entropy(x) {
  const c = new Array(256).fill(0);
  for (let i = 0; i < x.length; i++) c[x[i]]++;
  let h = 0; for (const n of c) if (n) { const p = n / x.length; h -= p * Math.log2(p); } return h;
}

console.log("### 文件: " + path.basename(file));
console.log("    size=" + b.length.toLocaleString() + "  base=0x" + BASE.toString(16) + "  entropy=" + entropy(b).toFixed(3));

const pages = new Map();
for (let o = 0; o + 4 <= b.length; o += 4) {
  const v = b.readUInt32LE(o);
  if (v >= imgLo && v < imgHi) continue;
  if (!isMMIO(v)) continue;
  if (looksASCII(v)) continue;
  if (looksRepeat(v)) continue;
  if ((v & 3) !== 0) continue;
  const pg = (((v >>> 16) << 16) >>> 0);
  let e = pages.get(pg); if (!e) { e = { n: 0, ex: new Map() }; pages.set(pg, e); }
  e.n++; e.ex.set(v, (e.ex.get(v) || 0) + 1);
}
const ranked = [...pages.entries()].filter(([, e]) => e.n >= 6).sort((a, c) => c[1].n - a[1].n);
const totalHits = [...pages.values()].reduce((a, e) => a + e.n, 0);
console.log("");
console.log("### 1. MMIO 候选页（64KiB 粒度, 命中>=6；总 " + pages.size + " 页 / " + totalHits.toLocaleString() + " 次）");
for (const [pg, e] of ranked.slice(0, 40)) {
  const top = [...e.ex.entries()].sort((x, y) => y[1] - x[1]).slice(0, 3).map(([v, c]) => "0x" + v.toString(16) + "x" + c).join(" ");
  console.log("  0x" + pg.toString(16).padStart(8, "0") + "  " + padL(e.n, 5) + "  " + top);
}
console.log("    [页数统计] 命中>=6 的页: " + ranked.length + "；命中>=20: " + ranked.filter(([, e]) => e.n >= 20).length + "；命中>=100: " + ranked.filter(([, e]) => e.n >= 100).length);

const text = b.toString("latin1");
const cls = new Map();
const re = /C[A-Z][A-Za-z0-9_]{2,34}(Driver|Manager|Service|Factory|Control|Info|Data|Base|Task|Handler)/g;
let m;
while ((m = re.exec(text)) !== null) cls.set(m[0], (cls.get(m[0]) || 0) + 1);
console.log("");
console.log("### 2. 类名（" + cls.size + " 个不同）");
const clsSorted = [...cls.entries()].sort((a, c) => c[1] - a[1]);
for (const [k, c] of clsSorted.slice(0, 60)) console.log("  " + pad(k, 40) + c);
const drv = clsSorted.filter(([k, c]) => /Driver$/.test(k));
console.log("  [驱动类] " + drv.length + " 个: " + drv.map(([k]) => k).join(", "));
const bySuffix = {};
for (const [k] of clsSorted) { const s = k.match(/(Driver|Manager|Service|Factory|Control|Info|Data|Base|Task|Handler)$/)[1]; bySuffix[s] = (bySuffix[s] || 0) + 1; }
console.log("  [按后缀] " + JSON.stringify(bySuffix));

const KW = ["LCDC","LCD","BackLight","backlight","BACKLIGHT","panel","Panel","VGlite","vg_lite","OpenVG","DST","mDST",
            "MENU","Menu","menu","BUTTON","Button","button","DIAL","Dial","dial","SWITCH","Switch","TOUCH","Touch",
            "KEY_","KeyCode","KER_","Shutter","SHUTTER","DSP","1DLOADER","ExtCSD","USIO","IPCU","EXIU","GPIO","GIC","DMA","eMMC","MMC","JPEG","AF_","AE_","AWB"];
console.log("");
console.log("### 3. 关键字连续命中");
for (const k of KW) {
  let n = 0, i = 0; while ((i = text.indexOf(k, i)) >= 0) { n++; i++; }
  if (n) console.log("  " + pad(k, 14) + padL(n, 5));
}

let runs = 0, longest = { n: 0, o: 0 }, cur = 0, st = 0;
for (let i = 0; i < b.length; i++) {
  const c = b[i];
  if (c >= 0x20 && c < 0x7f) { if (!cur) st = i; cur++; if (cur === 8) runs++; if (cur > longest.n) longest = { n: cur, o: st }; }
  else cur = 0;
}
console.log("");
console.log("### 4. 可打印串: >=8 字符 " + runs.toLocaleString() + " 段；最长 " + longest.n + " 字符 @0x" + longest.o.toString(16));