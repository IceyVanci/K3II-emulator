// s2_code.mjs — 用 ARM/Thumb 特征指令定位"真代码区"，并用它给 MMIO 命中定性
import fs from "node:fs";
const IMG = process.argv[2] || "_research/k3ii_decoded.bin";
const BASE = parseInt(process.argv[3] || "0x02000000", 16);
const b = fs.readFileSync(IMG); const N = b.length;
const HEX = (v) => "0x" + (v >>> 0).toString(16).padStart(8, "0");
const P = (s) => console.log(s);
const BLK = 0x10000, nb = Math.ceil(N / BLK);
const isMMIO = (v) => (v >= 0x20000000 && v <= 0x3FFFFFFF) || (v >= 0xC0000000 && v <= 0xD0FFFFFF) || (v >= 0xF0000000 && v <= 0xFFFFEFFF);
const looksASCII = (v) => { for (let i = 0; i < 32; i += 8) { const c = (v >>> i) & 0xff; if (c < 0x20 || c > 0x7e) return false; } return true; };
const looksRepeat = (v) => v === 0 || v === 0xFFFFFFFF || ((v & 0xFF) === ((v >>> 8) & 0xFF) && ((v >>> 8) & 0xFF) === ((v >>> 16) & 0xFF) && ((v >>> 16) & 0xFF) === (v >>> 24));

const rows = [];
let gBX = 0, gThumbBX = 0, gPush = 0;
for (let i = 0; i < nb; i++) {
  const s = i * BLK, e = Math.min(N, s + BLK);
  let bx = 0, tbx = 0, push = 0, mm = 0, bl = 0;
  const alpha = new Uint8Array(256);
  for (let o = s; o < e; o++) alpha[b[o]] = 1;
  let alphabet = 0; for (let k = 0; k < 256; k++) alphabet += alpha[k];
  for (let o = s; o + 4 <= e; o += 4) {
    const v = b.readUInt32LE(o);
    if ((v & 0x0FFFFFFF) === 0x012FFF1E) bx++;            // bx lr (任意条件)
    if ((v & 0xFFFFF000) === 0xE92D4000) push++;          // stmdb sp!,{...,lr}
    if ((v & 0x0F000000) === 0x0B000000 && (v >>> 28) !== 0xF) { // BL
      const imm = ((v & 0xFFFFFF) << 8) >> 8; // sign-extend 24
      const tgt = (BASE + o + 8 + (imm << 2)) >>> 0;
      if (tgt >= BASE && tgt < BASE + N && (tgt & 3) === 0) bl++;
    }
    if (v >= BASE && v < BASE + N) continue;
    if (!isMMIO(v) || looksASCII(v) || looksRepeat(v) || (v & 3)) continue;
    mm++;
  }
  for (let o = s; o + 2 <= e; o += 2) { if (b.readUInt16LE(o) === 0x4770) tbx++; }
  gBX += bx; gThumbBX += tbx; gPush += push;
  rows.push({ i, off: s, bx, tbx, push, mm, bl, alphabet });
}
P("### F. 代码特征指令全局计数");
P("  ARM  BX LR (0x?12FFF1E) = " + gBX);
P("  ARM  STMDB sp!,{..,lr} (0xE92D4xxx) = " + gPush);
P("  Thumb BX LR (半字 0x4770) = " + gThumbBX);
P("");
const totMM = rows.reduce((a, r) => a + r.mm, 0);
const codeBlocks = rows.filter(r => r.bx >= 20 || r.tbx >= 60);
const dataBlocks = rows.filter(r => r.bx < 2 && r.tbx < 6);
const codeMM = codeBlocks.reduce((a, r) => a + r.mm, 0);
const dataMM = dataBlocks.reduce((a, r) => a + r.mm, 0);
P("### G. 区块分类（阈值: 代码块 = ARM BX LR>=20 或 Thumb BX LR(0x4770)>=60）");
P("  代码块 " + codeBlocks.length + " / " + nb + "   数据块 " + dataBlocks.length + "   未定 " + (nb - codeBlocks.length - dataBlocks.length));
P("  MMIO 命中: 代码块内 " + codeMM + " (" + (100 * codeMM / totMM).toFixed(1) + "%)  数据块内 " + dataMM + " (" + (100 * dataMM / totMM).toFixed(1) + "%)");
P("  代码块覆盖字节 " + (codeBlocks.length * 64) + " KiB = " + (100 * codeBlocks.length * 64 * 1024 / N).toFixed(1) + "% 镜像");
P("  数据块覆盖字节 " + (dataBlocks.length * 64) + " KiB = " + (100 * dataBlocks.length * 64 * 1024 / N).toFixed(1) + "% 镜像");
P("");
P("  -- 代码块清单（按 ARM BX LR 密度降序，前 25）");
for (const r of [...codeBlocks].sort((x, y) => (y.bx + y.tbx / 3) - (x.bx + x.tbx / 3)).slice(0, 25))
  P("   va=" + HEX(BASE + r.off) + "  armBXLR=" + String(r.bx).padStart(5) + "  thumbBXLR=" + String(r.tbx).padStart(5) + "  push=" + String(r.push).padStart(4) + "  BL=" + String(r.bl).padStart(5) + "  mmio=" + String(r.mm).padStart(5));
P("");
P("  -- 数据块清单（mm 命中最高的前 15）");
for (const r of [...dataBlocks].sort((x, y) => y.mm - x.mm).slice(0, 15))
  P("   va=" + HEX(BASE + r.off) + "  mmio=" + String(r.mm).padStart(5) + "  armBXLR=" + String(r.bx).padStart(4) + "  thumbBXLR=" + String(r.tbx).padStart(4) + "  字节字母表=" + r.alphabet);
P("");
P("### H. 0xba0000..0xd40000 区段画像（top-40 命中的主要来源）");
{
  let s = 0xba0000, e = 0xd40000; const alpha = new Uint8Array(256);
  for (let o = s; o < e; o++) alpha[b[o]] = 1;
  let a = 0; for (let k = 0; k < 256; k++) a += alpha[k];
  P("  区段长度 " + ((e - s) / 1024 | 0) + " KiB  字节字母表大小=" + a);
  const hist = new Map(); for (let o = s; o < e; o++) hist.set(b[o], (hist.get(b[o]) || 0) + 1);
  P("  最高频字节: " + [...hist.entries()].sort((x, y) => y[1] - x[1]).slice(0, 12).map(([k, c]) => k.toString(16).padStart(2, "0") + ":" + (100 * c / (e - s)).toFixed(1) + "%").join(" "));
  // 16 位字统计
  const w16 = new Map(); for (let o = s; o + 2 <= e; o += 2) { const v = b.readUInt16LE(o); w16.set(v, (w16.get(v) || 0) + 1); }
  P("  不同 16 位字=" + w16.size + " (共 " + ((e - s) / 2) + ")  最高频: " + [...w16.entries()].sort((x, y) => y[1] - x[1]).slice(0, 8).map(([k, c]) => k.toString(16) + "x" + c).join(" "));
  for (const o of [0xba0000, 0xc50000, 0xd30000]) {
    P("  @0x" + o.toString(16) + " 256B:");
    for (let k = 0; k < 256; k += 32) { let h = ""; for (let j = 0; j < 32; j++) h += b[o + k + j].toString(16).padStart(2, "0") + " "; P("     " + h); }
  }
}
P("");
P("### I. 复位路径前 0x40 字节的实际语义线索（不做寄存器语义断言，仅列出字面量）");
{
  for (let o = 0x200; o < 0x320; o += 8) {
    const w = b.readUInt32LE(o);
    let lit = "";
    if ((w & 0x0F7F0000) === 0x051F0000) { const imm = w & 0xFFF; const tgt = BASE + o + 8 + imm; lit = "  ldr r" + ((w >>> 12) & 15) + ",[pc,#0x" + imm.toString(16) + "] -> 0x" + tgt.toString(16); }
    P("   va=" + HEX(BASE + o) + "  " + HEX(w) + lit);
  }
}
