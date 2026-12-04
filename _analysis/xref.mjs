// xref.mjs — 字面量交叉引用 + 基址偏移提取
// 用法: node _analysis/xref.mjs <image> <target-hex> [--base 0x02000000] [--span 0x1000] [--offsets]
import fs from "node:fs";
const a = process.argv.slice(2);
const file = a[0], target = parseInt(a[1], 16);
const arg = (n, d) => { const i = a.indexOf(n); return i >= 0 ? parseInt(a[i + 1], 16) : d; };
const BASE = arg("--base", 0x02000000), SPAN = arg("--span", 0x1000);
const showOff = a.includes("--offsets");
const b = fs.readFileSync(file);
const words = b.length >> 2;
const rd = (i) => b.readUInt32LE(i * 4);
const hx = (n) => "0x" + (n >>> 0).toString(16).padStart(8, "0");

const lit = Buffer.alloc(4); lit.writeUInt32LE(target >>> 0, 0);
const sites = []; let p = 0;
while ((p = b.indexOf(lit, p)) >= 0) { if ((p & 3) === 0) sites.push(p >>> 2); p++; }

const refs = [];
for (const w of sites) {
  const litAddr = BASE + w * 4;
  for (let i = Math.max(0, w - (SPAN >> 2)); i < w; i++) {
    const ins = rd(i);
    if ((ins & 0x0F7F0000) !== 0x051F0000 && (ins & 0x0F7F0000) !== 0x059F0000) continue;
    const U = (ins >>> 23) & 1, imm = ins & 0xFFF, pcv = BASE + i * 4 + 8;
    // 注意：这里**不能 break**。同一个字面量池槽常被多个函数各自加载，
    // 只取最早一条会漏掉后续所有引用（实测：0x022E7728 有 4 条，只报 1 条）。
    if (((pcv + (U ? imm : -imm)) >>> 0) === (litAddr >>> 0)) refs.push({ i, insAddr: BASE + i * 4, reg: (ins >>> 12) & 15, litAddr });
  }
}

// 偏移提取：在引用点之后 N 条指令里找 [base,#imm] 形式的 LDR/STR/LDRB/STRB
function offsets(i0, reg, n) {
  const acc = new Map();
  for (let k = i0 + 1; k < Math.min(i0 + n, words); k++) {
    const ins = rd(k);
    const op = (ins >>> 25) & 7;
    if (op !== 2) continue;
    const P = (ins >>> 24) & 1, U = (ins >>> 23) & 1, B = (ins >>> 22) & 1, L = (ins >>> 20) & 1;
    const Rn = (ins >>> 16) & 15, imm = ins & 0xFFF;
    if (!P || !U || Rn !== reg) continue;
    const key = (L ? "R" : "W") + (B ? "8" : "32") + ":" + hx(imm);
    acc.set(key, (acc.get(key) || 0) + 1);
  }
  return [...acc.entries()].sort();
}

console.log("target " + hx(target) + "  出现点 " + sites.length + "，LDR 引用 " + refs.length);
all: {
  if (!showOff) { for (const o of refs.slice(0, 40)) console.log("  " + hx(o.insAddr) + "  r" + o.reg + " <- [" + hx(o.litAddr) + "]"); break all; }
  const agg = new Map();
  for (const o of refs) {
    const ofs = offsets(o.i, o.reg, 60);
    const tag = o.insAddr + " r" + o.reg;
    console.log("  " + tag + "  → " + (ofs.length ? ofs.map(([k]) => k).join(" ") : "(60 条内无 [r" + o.reg + ",#imm] 访问)"));
    for (const [k, c] of ofs) agg.set(k, (agg.get(k) || 0) + c);
  }
  console.log("");
  console.log("== 汇总：被访问的偏移（op:width:offset ×次数）==");
  const rows = [...agg.entries()].sort((x, y) => y[1] - x[1]);
  for (const [k, c] of rows) console.log("  " + k.padEnd(16) + " x" + c);
  console.log("  合计 " + rows.length + " 个不同偏移");
}