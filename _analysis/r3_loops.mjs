// r3_loops.mjs - 全局回跳循环扫描 + 循环体内 DDR/PHY 访问追踪
import fs from "node:fs";
import { dec } from "./r3_arm.mjs";
const BASE = 0x02000000;
const b = fs.readFileSync("_research/k3ii_decoded.bin");
const words = b.length >> 2;
const hex = (n) => "0x" + (n >>> 0).toString(16).padStart(8, "0");
const w32 = (a) => b.readUInt32LE((a - BASE) >>> 0);
const isDDR = (a) => (a >= 0x20050000 && a < 0x2005F000) || (a >= 0x20060000 && a < 0x20061000);

// 线性追踪：从 from 到 to，跟踪寄存器指向的外设基址
function trace(from, to) {
  const reg = new Array(16).fill(null); // {addr} | {idx:true, base}
  const out = [];
  for (let a = from; a <= to; a += 4) {
    const d = dec(a);
    if (d.kind === "mem" && d.P && d.imm !== undefined) {
      const bse = reg[d.Rn];
      if (bse && typeof bse.addr === "number") {
        const abs = (bse.addr + d.imm) >>> 0;
        if (isDDR(abs)) out.push({ at: a, abs, L: d.L, B: d.B, ins: d.text, rn: d.Rn, imm: d.imm, idx: !!bse.idx });
      }
    }
    // 基址装载
    if (((d.kind === "mem") && d.L && d.Rn === 15 && d.imm !== undefined)) {
      const litAddr = (a + 8 + d.imm) >>> 0;
      let val = null;
      if (litAddr >= BASE && litAddr < BASE + b.length) val = w32(litAddr);
      reg[d.Rd] = val === null ? null : { addr: val, idx: false };
    } else if (d.kind === "dp" && (d.op === 4 || d.op === 2) && d.imm !== null) { // add/sub imm
      const s = reg[d.Rn];
      if (s && typeof s.addr === "number") reg[d.Rd] = { addr: (s.addr + (d.op === 4 ? d.imm : -d.imm)) >>> 0, idx: s.idx };
      else reg[d.Rd] = null;
    } else if (d.kind === "dp" && d.op === 4 && d.imm === null) { // add reg,reg
      const s = reg[d.Rn];
      reg[d.Rd] = s ? { addr: s.addr, idx: true } : null;
    } else if (d.kind === "dp" && d.op === 13) { // mov imm
      reg[d.Rd] = null;
    } else if (d.kind === "dp" && d.Rd !== undefined && typeof d.Rd === "number") {
      reg[d.Rd] = null;
    }
    if (d.kind === "bl" || d.kind === "bx") { /* 调用后寄存器状态未知，保守清空易失寄存器 */ for (const k of [0,1,2,3,12]) reg[k] = null; }
  }
  return out;
}

// 收集全部循环
const loops = [];
for (let a = 0x02000200; a < BASE + b.length - 4; a += 4) {
  const d = dec(a);
  if (d.kind === "bcc" && d.tgt !== undefined && d.tgt < a && a - d.tgt <= 0x400) {
    loops.push({ head: d.tgt, tail: a, cond: d.text.split(" ")[0] });
  }
}
console.log("扫描区间 0x02000200.." + hex(BASE + b.length) + "，回跳分支(候选循环) " + loops.length + " 个");
let hit = 0;
for (const L of loops) {
  const acc = trace(L.head, L.tail);
  if (!acc.length) continue;
  hit++;
  console.log("\n=== 循环 " + hex(L.head) + " -> " + hex(L.tail) + "  (" + ((L.tail - L.head) / 4 + 1) + " 条) 尾部条件 " + L.cond);
  for (const x of acc) console.log("   " + hex(x.at) + "  " + (x.L ? "R" : "W") + "32 " + hex(x.abs) + " (off " + hex(x.abs - (x.abs < 0x20060000 ? 0x20050000 : 0x20060000), 4) + ")  " + x.ins);
}
console.log("\n含 DDR/PHY 访问的循环: " + hit);
