
// r4_hunt.mjs — 向量表 + 外设基址普查（pc-rel LDR 字面量池 + MOVW/MOVT 配对）+ 偏移提取
import fs from "node:fs";
const file = process.argv[2] || "_research/k3ii_decoded.bin";
const NTOP = parseInt(process.argv[3] || "40", 16);
const BASE = 0x02000000;
const b = fs.readFileSync(file);
const N = b.length >> 2;
const rd = i => b.readUInt32LE(i * 4);
const hx = n => "0x" + (n >>> 0).toString(16).padStart(8, "0");
const inImg = a => a >= BASE && a < BASE + b.length;

// ---------- 1. 向量表 ----------
console.log("== 1) 向量表 @ 0x02000000 (前 8 个字) ==");
const names = ["Reset","Undefined","SWI/SVC","PrefetchAbort","DataAbort","(Reserved)","IRQ","FIQ"];
for (let i = 0; i < 8; i++) {
  const ins = rd(i), addr = BASE + i * 4;
  let tgt = null, note;
  if ((ins & 0x0FFF0000) === 0x059F0000) {
    const U = (ins >>> 23) & 1, imm = ins & 0xFFF;
    tgt = (addr + 8 + (U ? imm : -imm)) >>> 0;
    note = "ldr pc,[pc,#" + (U ? "+" : "-") + "0x" + imm.toString(16) + "]";
  } else note = "NOT-ldrpc " + hx(ins);
  let body = "";
  if (tgt !== null && inImg(tgt)) { const w = rd((tgt - BASE) >> 2); body = "  word@tgt=" + hx(w) + (((w & 0x0FFF0000) === 0x059F0000) || ((w & 0x0FFF0000) === 0x051F0000) ? " (又是 ldr/ldrpc)" : ""); }
  console.log("  [" + i + "] " + hx(addr) + "  " + hx(ins) + "  " + note.padEnd(22) + " -> " + (tgt !== null ? hx(tgt) : "?") + "   " + names[i] + body);
}

// ---------- 2. 偏移提取（沿用 xref.mjs 语义）----------
function offsets(i0, reg, n) {
  const acc = new Map();
  for (let k = i0 + 1; k < Math.min(i0 + n, N); k++) {
    const ins = rd(k);
    if (((ins >>> 25) & 7) !== 2) continue;
    const P = (ins >>> 24) & 1, U = (ins >>> 23) & 1, B = (ins >>> 22) & 1, L = (ins >>> 20) & 1;
    const Rn = (ins >>> 16) & 15, imm = ins & 0xFFF;
    if (!P || !U || Rn !== reg) continue;
    const key = (L ? "R" : "W") + (B ? "8" : "32") + ":" + hx(imm);
    acc.set(key, (acc.get(key) || 0) + 1);
  }
  return acc;
}
const isPeriph = v => (v >= 0x30000000 && v < 0x40000000) || (v >= 0xFF000000 && v < 0xFFFF0000);

// ---------- 3a. pc-rel LDR 字面量池引用 ----------
const refs = new Map(); // value -> [{site, reg, kind}]
function addRef(v, site, reg, kind) { if (!refs.has(v)) refs.set(v, []); refs.get(v).push({ site, reg, kind }); }
for (let i = 0; i < N; i++) {
  const ins = rd(i);
  // cond=1110, bits27-26=01, I=0, P=1, L=1 (LDR)
  if ((ins & 0x0F3F0000) !== 0x051F0000) continue; // bits: 27-24=0101(LDR P=1), bit25=0, bit21(B)=0
  const U = (ins >>> 23) & 1, imm = ins & 0xFFF, rd_ = (ins >>> 12) & 15;
  if (rd_ === 15) continue;
  const t = (BASE + i * 4 + 8 + (U ? imm : -imm)) >>> 0;
  if ((t & 3) !== 0 || !inImg(t)) continue;
  const v = rd((t - BASE) >> 2);
  if (isPeriph(v)) addRef(v, BASE + i * 4, rd_, "ldr-lit");
}
// ---------- 3b. MOVW/MOVT 配对 ----------
let movwCount = 0;
for (let i = 0; i < N; i++) {
  const ins = rd(i);
  if ((ins & 0x0FF00000) !== 0x03000000) continue;      // MOVW
  const d = (ins >>> 12) & 15;
  const lo = (((ins >>> 16) & 0xF) << 12) | (ins & 0xFFF);
  for (let k = i + 1; k <= i + 6 && k < N; k++) {
    const w = rd(k);
    if ((w & 0x0FF00000) !== 0x03400000) continue;    // MOVT
    if (((w >>> 12) & 15) !== d) continue;
    const hi = (((w >>> 16) & 0xF) << 12) | (w & 0xFFF);
    const v = ((hi << 16) | lo) >>> 0;
    if (isPeriph(v)) { addRef(v, BASE + i * 4, d, "movw/movt@+" + (k - i)); movwCount++; }
    break;
  }
}

// ---------- 4. 按基址汇总 ----------
const rows = [];
for (const [v, arr] of refs) {
  const agg = new Map();
  for (const r of arr) for (const [k, c] of offsets((r.site - BASE) >> 2, r.reg, 60)) agg.set(k, (agg.get(k) || 0) + c);
  rows.push({ v, n: arr.length, agg });
}
rows.sort((x, y) => y.n - x.n);
console.log("");
console.log("== 2) 外设基址普查：字面量/MOVW-MOVT 引用点数 TOP ==");
console.log("  (movw/movt 配对数=" + movwCount + "，不同基址总数=" + rows.length + ")");
for (const r of rows.slice(0, NTOP)) {
  const offs = [...r.agg.entries()].sort((a, c) => c[1] - a[1]).map(([k, c]) => k + "x" + c).join(" ");
  console.log("  " + hx(r.v) + "  refs=" + String(r.n).padStart(4) + "  " + (offs || "(无偏移)"));
}
