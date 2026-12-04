
import fs from "node:fs";
const b = fs.readFileSync("_research/k3ii_decoded.bin");
const BASE = 0x02000000, N = b.length >> 2, rd = i => b.readUInt32LE(i * 4);
const hx = n => "0x" + (n >>> 0).toString(16).padStart(8, "0");
const w = a => rd((a - BASE) >> 2);
console.log("== IRQ 入口 0x02000044..0x02000084（pc-rel 目标已按绝对地址计算）==");
for (let a = 0x02000044; a <= 0x02000084; a += 4) {
  const v = w(a); let note = "";
  if ((v & 0x0F7F0000) === 0x051F0000) { const U = (v >>> 23) & 1, im = v & 0xFFF; const t = (a + 8 + (U ? im : -im)) >>> 0; note = "LDR r" + ((v >>> 12) & 15) + ",[pc,#" + (U ? "+" : "-") + hx(im) + "] -> " + hx(t) + "  (值=" + hx(w(t)) + ")"; }
  else if ((v & 0x0F000000) === 0x0A000000) { let im = v & 0xFFFFFF; if (im & 0x800000) im -= 0x1000000; note = "B -> " + hx((a + 8 + im * 4) >>> 0); }
  else if ((v & 0x0FF00000) === 0x03000000) note = "MOVW r" + ((v >>> 12) & 15) + ",#" + hx((((v >>> 16) & 0xF) << 12) | (v & 0xFFF));
  else if ((v & 0x0FF00000) === 0x03400000) note = "MOVT r" + ((v >>> 12) & 15) + ",#" + hx((((v >>> 16) & 0xF) << 12) | (v & 0xFFF));
  console.log("  " + hx(a) + "  " + hx(v) + "  " + note);
}
console.log("\n== 各向量目标首 6 字 ==");
for (const t of [0x02000200, 0x022ec154, 0x022ec204, 0x022ec27c, 0x022ec28c, 0x022ec2c0]) {
  const ws = []; for (let k = 0; k < 6; k++) ws.push(hx(rd(((t - BASE) >> 2) + k)));
  console.log("  " + hx(t) + " : " + ws.join(" "));
}
console.log("\n== 0x022ec154 起 12 条（Undefined 处理）==");
for (let a = 0x022ec154; a < 0x022ec194; a += 4) {
  const v = w(a); let note = "";
  if ((v & 0x0F7F0000) === 0x051F0000) { const U = (v >>> 23) & 1, im = v & 0xFFF; const t = (a + 8 + (U ? im : -im)) >>> 0; note = "LDR r" + ((v >>> 12) & 15) + " -> literal " + hx(t) + " (值=" + hx(w(t)) + ")"; }
  else if ((v & 0x0F000000) === 0x0A000000) { let im = v & 0xFFFFFF; if (im & 0x800000) im -= 0x1000000; note = "B -> " + hx((a + 8 + im * 4) >>> 0); }
  console.log("  " + hx(a) + "  " + hx(v) + "  " + note);
}
