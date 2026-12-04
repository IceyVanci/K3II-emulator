
// r4_probe.mjs — 向量表细节 + 0x308FF100 命中上下文 + 指定基址逐点明细 + 立即数直方图
import fs from "node:fs";
const file = process.argv[2], mode = process.argv[3] || "all";
const BASE = 0x02000000;
const b = fs.readFileSync(file);
const N = b.length >> 2;
const rd = i => b.readUInt32LE(i * 4);
const hx = n => "0x" + (n >>> 0).toString(16).padStart(8, "0");
const inImg = a => a >= BASE && a < BASE + b.length;
const at = a => { const i = (a - BASE) >>> 2; return i >= 0 && i < N ? rd(i) : null; };

const OPS = {0:"AND",1:"EOR",2:"SUB",3:"RSB",4:"ADD",5:"ADC",6:"SBC",7:"RSC",8:"TST",9:"TEQ",10:"CMP",11:"CMN",12:"ORR",13:"MOV",14:"BIC",15:"MVN"};
function dpImm(ins) {
  if ((ins & 0x0C000000) !== 0) return null;
  if (((ins >>> 25) & 1) !== 1) return null;
  const op = (ins >>> 21) & 15; if (op < 8) return null;
  const d = (ins >>> 12) & 15, n = (ins >>> 16) & 15;
  let imm = ins & 0xFF; const rot = ((ins >>> 8) & 0xF) * 2;
  imm = rot ? (((imm >>> rot) | (imm << (32 - rot))) >>> 0) : imm;
  return { op: OPS[op], d, n, imm };
}
function memOp(ins) {
  if (((ins >>> 25) & 7) !== 2) return null;
  const P = (ins >>> 24) & 1, U = (ins >>> 23) & 1, B = (ins >>> 22) & 1, L = (ins >>> 20) & 1;
  const Rn = (ins >>> 16) & 15, Rd_ = (ins >>> 12) & 15, imm = ins & 0xFFF;
  if (!P) return null;
  return { L, B, Rn, Rd: Rd_, off: U ? imm : -imm };
}

// ---------- A. 向量表字面量池 ----------
console.log("== A) 向量表字面量池 0x02000020..0x02000040 ==");
for (let a = 0x02000020; a < 0x02000040; a += 4) console.log("  " + hx(a) + "  " + hx(at(a)));
console.log("  [6] IRQ 处 0x02000018 = 0xea000009 (B) -> 0x02000044");
for (let a = 0x02000044; a < 0x0200005c; a += 4) {
  const w = at(a); let note = "";
  const dp = dpImm(w); if (dp) note = dp.op + " r" + dp.d + ", #" + hx(dp.imm);
  const m = memOp(w); if (m) note = (m.L ? "LDR" : "STR") + " r" + m.Rd + ", [r" + m.Rn + ", #" + hx(m.off >>> 0) + "]";
  console.log("    " + hx(a) + "  " + hx(w) + "   " + note);
}

// ---------- B. 0x308FF100 全镜像命中上下文 ----------
if (mode === "all" || mode === "ctx") {
  const lit = Buffer.alloc(4); lit.writeUInt32LE(0x308FF100, 0);
  const hits = []; let p = 0;
  while ((p = b.indexOf(lit, p)) >= 0) { hits.push(p); p += 1; }
  console.log("\n== B) 0x308FF100 字面出现 = " + hits.length + " 次（含非对齐）==");
  const al = hits.filter(o => (o & 3) === 0);
  console.log("   4 字节对齐 = " + al.length);
  // 是否位于"看起来像代码"的区段：看其后 8 个字里有多少是 cond=1110 的指令
  let codeish = 0;
  for (const o of al) { const i = o >> 2; let c = 0; for (let k = 1; k <= 8; k++) { if (i + k < N && (rd(i + k) >>> 28) === 0xE) c++; } if (c >= 6) codeish++; }
  console.log("   其后 8 字中 >=6 个 cond=1110 的命中点数 = " + codeish + " / " + al.length);
  console.log("   前 6 个命中点（镜像地址 + 上下文 3 字）:");
  for (const o of al.slice(0, 6)) {
    const a = BASE + o, i = o >> 2;
    console.log("    @" + hx(a) + "  前: " + [1, 2, 3].map(k => hx(rd(i - k))).join(" ") + "  |  " + hx(0x308FF100) + "  |  后: " + [1, 2, 3].map(k => hx(rd(i + k))).join(" "));
  }
  // 是否有指令以 pc 相对方式指向这些字面量（任意 LDR/LDRB/LDRH/STR）
  let pcRefs = 0, pcForms = {};
  for (const o of al) {
    const i = o >> 2, la = BASE + o;
    for (let k = Math.max(0, i - 1024); k < i; k++) {
      const ins = rd(k);
      if ((ins & 0x0C000000) !== 0x04000000) continue; // bits27-26=01
      const I = (ins >>> 25) & 1, P = (ins >>> 24) & 1, U = (ins >>> 23) & 1, W = (ins >>> 21) & 1, L = (ins >>> 20) & 1;
      if (I !== 0 || P !== 1 || W !== 0) continue;
      const imm = ins & 0xFFF, pcv = BASE + k * 4 + 8;
      if (((pcv + (U ? imm : -imm)) >>> 0) === la) { pcRefs++; const key = (L ? "L" : "S") + "b" + ((ins >>> 22) & 1); pcForms[key] = (pcForms[key] || 0) + 1; break; }
    }
  }
  console.log("   被 pc 相对 LDR/STR 直接引用的命中点数 = " + pcRefs + "  " + JSON.stringify(pcForms));
}

// ---------- C. 指定基址逐点明细 ----------
if (mode === "all" || mode === "sites") {
  const bases = (process.argv[4] || "").split(",").filter(Boolean).map(s => parseInt(s, 16) >>> 0);
  for (const target of bases) {
    const lit = Buffer.alloc(4); lit.writeUInt32LE(target, 0);
    const lits = []; let p = 0;
    while ((p = b.indexOf(lit, p)) >= 0) { if ((p & 3) === 0) lits.push(BASE + p); p++; }
    console.log("\n== C) 基址 " + hx(target) + " 字面量 " + lits.length + " 个 ==");
    const sites = [];
    for (let i = 0; i < N; i++) {
      const ins = rd(i);
      // pc-rel LDR reg, [pc,#imm]
      if ((ins & 0x0F3F0000) === 0x051F0000) {
        const U = (ins >>> 23) & 1, imm = ins & 0xFFF, d = (ins >>> 12) & 15;
        if (d !== 15) { const t = (BASE + i * 4 + 8 + (U ? imm : -imm)) >>> 0; if (inImg(t) && rd((t - BASE) >> 2) === target) sites.push({ i, reg: d, kind: "ldr-lit" }); }
      }
      if ((ins & 0x0FF00000) === 0x03000000) {
        const d = (ins >>> 12) & 15, lo = (((ins >>> 16) & 0xF) << 12) | (ins & 0xFFF);
        for (let k = i + 1; k <= i + 6 && k < N; k++) {
          const w = rd(k); if ((w & 0x0FF00000) !== 0x03400000 || ((w >>> 12) & 15) !== d) continue;
          const hi = (((w >>> 16) & 0xF) << 12) | (w & 0xFFF);
          if (((hi << 16) | lo) >>> 0 === target) sites.push({ i, reg: d, kind: "movw/movt" });
          break;
        }
      }
    }
    console.log("   引用点 = " + sites.length);
    const agg = new Map(); const imms = new Map();
    for (const s of sites) {
      const ofs = [];
      for (let k = s.i + 1; k < Math.min(s.i + 61, N); k++) {
        const ins = rd(k);
        const m = memOp(ins);
        if (m && m.Rn === s.reg && m.off >= 0) { const key = (m.L ? "R" : "W") + (m.B ? "8" : "32") + ":" + hx(m.off); agg.set(key, (agg.get(key) || 0) + 1); ofs.push(key); }
        const dp = dpImm(ins);
        if (dp && (dp.op === "MOV" || dp.op === "ORR" || dp.op === "BIC") && dp.imm !== 0) imms.set(hx(dp.imm), (imms.get(hx(dp.imm)) || 0) + 1);
      }
      console.log("   " + hx(BASE + s.i * 4) + " r" + s.reg + " " + s.kind.padEnd(10) + " → " + (ofs.join(" ") || "(60 条内无访问)"));
    }
    console.log("   -- 偏移汇总 --");
    for (const [k, c] of [...agg.entries()].sort((x, y) => y[1] - x[1])) console.log("     " + k.padEnd(16) + " x" + c);
    console.log("   -- 60 条窗口内 MOV/ORR/BIC 立即数（前 40，可能就是中断号/掩码）--");
    for (const [k, c] of [...imms.entries()].sort((x, y) => y[1] - x[1]).slice(0, 40)) console.log("     " + k + " x" + c);
  }
}
