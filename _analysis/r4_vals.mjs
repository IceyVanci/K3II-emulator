
// r4_vals.mjs — 0x308FF100 命中结构 + 写入值提取
import fs from "node:fs";
const file = process.argv[2], basesArg = process.argv[3] || "";
const BASE = 0x02000000;
const b = fs.readFileSync(file); const N = b.length >> 2;
const rd = i => b.readUInt32LE(i * 4);
const hx = n => "0x" + (n >>> 0).toString(16).padStart(8, "0");
const inImg = a => a >= BASE && a < BASE + b.length;

// --- 1. 0x308FF100 命中的窗口结构 ---
const lit = Buffer.alloc(4); lit.writeUInt32LE(0x308FF100, 0);
const hits = []; let p = 0; while ((p = b.indexOf(lit, p)) >= 0) { if ((p & 3) === 0) hits.push(p); p++; }
console.log("== 0x308FF100 命中 " + hits.length + " ==, 前 3 个 12 字窗口:");
for (const o of hits.slice(0, 3)) {
  const i = o >> 2;
  const ws = []; for (let k = -5; k <= 7; k++) ws.push((k === 0 ? "*" : " ") + hx(rd(i + k)));
  console.log("  @" + hx(BASE + o) + " " + ws.join(" "));
}
// 后一个词是否为 0x308ff104 / 0x308ff108
let n104 = 0, n108 = 0, adr = 0;
for (const o of hits) {
  const i = o >> 2;
  if (rd(i + 1) === 0x308ff104) n104++;
  if (rd(i + 1) === 0x308ff108) n108++;
  for (let k = Math.max(0, i - 1024); k < i; k++) {
    const ins = rd(k);
    if ((ins & 0x0FFF0000) !== 0x028F0000 && (ins & 0x0FFF0000) !== 0x024F0000) continue; // ADD/SUB rX,pc,#imm
    const U = (ins >>> 23) & 1, imm = ins & 0xFFF, rot = ((ins >>> 8) & 0xF) * 2;
    const v = rot ? (((imm >>> rot) | (imm << (32 - rot))) >>> 0) : imm;
    if (((BASE + k * 4 + 8 + (U ? v : -v)) >>> 0) === (BASE + o)) { adr++; break; }
  }
}
console.log("  后一 word == 0x308ff104 的命中数=" + n104 + ", == 0x308ff108 的=" + n108 + ", 由 ADD/SUB pc 计算得到的=" + adr);

// --- 2. 写入值提取（给定基址）---
const OPS = {0:"AND",1:"EOR",2:"SUB",3:"RSB",4:"ADD",5:"ADC",6:"SBC",7:"RSC",8:"TST",9:"TEQ",10:"CMP",11:"CMN",12:"ORR",13:"MOV",14:"BIC",15:"MVN"};
function dpImm(ins){ if((ins&0x0C000000)!==0||((ins>>>25)&1)!==1) return null; const op=(ins>>>21)&15; if(op<8) return null;
  let imm=ins&0xFF; const rot=((ins>>>8)&0xF)*2; imm=rot?(((imm>>>rot)|(imm<<(32-rot)))>>>0):imm; return {op:OPS[op],d:(ins>>>12)&15,imm}; }
function memOp(ins){ if(((ins>>>25)&7)!==2) return null; const P=(ins>>>24)&1,U=(ins>>>23)&1,B=(ins>>>22)&1,L=(ins>>>20)&1;
  if(!P) return null; return {L,B,Rn:(ins>>>16)&15,Rd:(ins>>>12)&15,off:U?(ins&0xFFF):-(ins&0xFFF)}; }
function valOf(i, reg){ // 在 i 之前 8 条内找 reg 的值来源
  for (let k = i - 1; k >= Math.max(0, i - 8); k--) {
    const ins = rd(k);
    if ((ins & 0xFFF00000) === 0xE1A00000) { if (((ins >>> 12) & 15) !== reg) return null; if (ins & 0xFFF) return null; continue; }
    const dp = dpImm(ins);
    if (dp && dp.d === reg) { if (dp.op === "MOV") return { v: dp.imm, src: "MOV" }; if (dp.op === "ORR") return { v: dp.imm, src: "ORR" }; if (dp.op === "BIC") return { v: dp.imm, src: "BIC" }; return null; }
    if ((ins & 0x0FF00000) === 0x03000000 && ((ins >>> 12) & 15) === reg) {
      const lo = (((ins >>> 16) & 0xF) << 12) | (ins & 0xFFF);
      for (let j = k + 1; j <= k + 6 && j < i; j++) { const w = rd(j);
        if ((w & 0x0FF00000) === 0x03400000 && ((w >>> 12) & 15) === reg) { const hi = (((w >>> 16) & 0xF) << 12) | (w & 0xFFF); return { v: ((hi << 16) | lo) >>> 0, src: "MOVW/MOVT" }; } }
      return { v: lo, src: "MOVW" };
    }
    if ((ins & 0x0F3F0000) === 0x051F0000 && ((ins >>> 12) & 15) === reg) {
      const U = (ins >>> 23) & 1, imm = ins & 0xFFF, t = (BASE + k * 4 + 8 + (U ? imm : -imm)) >>> 0;
      if (inImg(t)) return { v: rd((t - BASE) >> 2), src: "LDR-lit" };
    }
  }
  return null;
}
for (const s0 of basesArg.split(",").filter(Boolean)) {
  const target = parseInt(s0, 16) >>> 0;
  const L = Buffer.alloc(4); L.writeUInt32LE(target, 0); let q = 0; const lits = [];
  while ((q = b.indexOf(L, q)) >= 0) { if ((q & 3) === 0) lits.push(q); q++; }
  const sites = [];
  for (let i = 0; i < N; i++) {
    const ins = rd(i);
    if ((ins & 0x0F3F0000) === 0x051F0000) { const U = (ins >>> 23) & 1, imm = ins & 0xFFF, d = (ins >>> 12) & 15;
      if (d !== 15) { const t = (BASE + i * 4 + 8 + (U ? imm : -imm)) >>> 0; if (inImg(t) && rd((t - BASE) >> 2) === target) sites.push({ i, reg: d }); } }
  }
  console.log("\n== 写入值提取 " + hx(target) + "：引用点 " + sites.length + " ==");
  const rows = new Map();
  for (const s of sites) {
    for (let k = s.i + 1; k < Math.min(s.i + 61, N); k++) {
      const m = memOp(rd(k));
      if (!m || m.Rn !== s.reg || m.L || m.off < 0 || m.off > 0x60) continue;
      const v = valOf(k, m.Rd);
      if (!v) continue;
      const key = "W" + hx(m.off) + " <- " + v.src + " " + hx(v.v);
      rows.set(key, (rows.get(key) || 0) + 1);
    }
  }
  for (const [k, c] of [...rows.entries()].sort((a, c) => c[1] - a[1]).slice(0, 45)) console.log("   " + k + "  x" + c);
}
