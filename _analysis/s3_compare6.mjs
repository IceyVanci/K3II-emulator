
import fs from "node:fs";
import crypto from "node:crypto";
const a = fs.readFileSync("_research/k3ii_decoded.bin");
const b = fs.readFileSync("_research/p645z_decoded.bin");
const cut = a.length;
const out = {};
const padFrac = (buf, from, to) => { let p = 0; for (let i = from; i < to; i++) if (buf[i] === 0 || buf[i] === 255) p++; return +(100 * p / (to - from)).toFixed(1); };
out.padPct = {
  A_whole: padFrac(a, 0, a.length),
  A_primary16M: padFrac(a, 0, 0x1000000),
  B_whole: padFrac(b, 0, b.length),
  B_primary16M: padFrac(b, 0, 0x1000000),
};
const constKind = (buf, o) => { const v = buf[o]; for (let i = 1; i < 16; i++) if (buf[o + i] !== v) return -1; return v === 0 ? 0 : v === 255 ? 255 : 1; };
const count = { const0: 0, constFF: 0, constOther: 0, mixed: 0 };
for (let o = 0; o + 16 <= cut; o += 16) { const k = constKind(b, o); if (k === 0) count.const0++; else if (k === 255) count.constFF++; else if (k === 1) count.constOther++; else count.mixed++; }
out.B16Blocks = { total: cut / 16, ...count };

// 去掉常数填充块后的复用量
const setA = new Set();
for (let o = 0; o + 16 <= a.length; o += 16) setA.add(crypto.createHash("sha1").update(a.subarray(o, o + 16)).digest("hex"));
let re = 0, tot = 0;
for (let o = 0; o + 16 <= cut; o += 16) {
  if (constKind(b, o) >= 0) continue;
  tot++; if (setA.has(crypto.createHash("sha1").update(b.subarray(o, o + 16)).digest("hex"))) re++;
}
out.reuse16_nonConst = { blocks: tot, reused: re, pct: +(100 * re / tot).toFixed(1) };

// 对齐相同块，剔除常数
let al = 0, alTot = 0;
for (let o = 0; o + 16 <= cut; o += 16) { if (constKind(b, o) >= 0) continue; alTot++; if (a.compare(b, o, o + 16, o, o + 16) === 0) al++; }
out.alignedSame16_nonConst = { blocks: alTot, same: al, pct: +(100 * al / alTot).toFixed(1) };

// 32 字节非对齐内容复用（更强的"同源代码"证据），剔除含长 0/FF 的块
let re32 = 0, tot32 = 0;
const setA32 = new Set();
for (let o = 0; o + 32 <= a.length; o += 16) setA32.add(crypto.createHash("sha1").update(a.subarray(o, o + 32)).digest("hex"));
for (let o = 0; o + 32 <= cut; o += 16) {
  const s = b.subarray(o, o + 32); let zf = 0; for (const v of s) if (v === 0 || v === 255) zf++;
  if (zf > 8) continue; tot32++;
  if (setA32.has(crypto.createHash("sha1").update(s).digest("hex"))) re32++;
}
out.reuse32_dense = { blocks: tot32, reused: re32, pct: +(100 * re32 / tot32).toFixed(1) };
fs.writeFileSync("_analysis/s3_sets6.json", JSON.stringify(out, null, 1));
console.log(JSON.stringify(out, null, 1));
