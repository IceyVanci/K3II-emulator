
import fs from "node:fs";
const b = fs.readFileSync("_research/k3ii_decoded.bin");
const BASE = 0x02000000, N = b.length >> 2, rd = i => b.readUInt32LE(i * 4);
const hx = n => "0x" + (n >>> 0).toString(16).padStart(8, "0");
const cnt = v => { const L = Buffer.alloc(4); L.writeUInt32LE(v >>> 0, 0); let c = 0, p = 0; while ((p = b.indexOf(L, p)) >= 0) { c++; p++; } return c; };
console.log("== 指令编码计数 ==");
for (const v of [0xe08ff100, 0x308ff100, 0xe08ff104, 0x308ff104, 0xe08ff108, 0x308ff108, 0xe28ff100])
  console.log("  " + hx(v) + "  x" + cnt(v));
console.log("  原始字节 @0x020424c0 =", [...b.subarray(0x0424c0 - 4, 0x0424c0 + 8)].map(x => x.toString(16).padStart(2, "0")).join(" "));
console.log("  原始字节 @0x02045a94 =", [...b.subarray(0x045a94 - 4, 0x045a94 + 8)].map(x => x.toString(16).padStart(2, "0")).join(" "));

console.log("\n== IRQ 钩子 ==");
for (const a of [0x02000018, 0x02000034, 0x02000038, 0x02000080, 0x02000084, 0x02000088, 0x0200008c]) {
  const w = rd((a - BASE) >> 2);
  console.log("  " + hx(a) + " = " + hx(w));
}
// 0x02000044 起 12 条反汇编式
console.log("\n== 0x02000044 IRQ 入口 12 条 ==");
for (let a = 0x02000044; a < 0x02000074; a += 4) {
  const w = rd((a - BASE) >> 2);
  let note = "";
  if ((w & 0x0FFF0000) === 0x059F0000) { const U = (w >>> 23) & 1, im = w & 0xFFF; note = "LDR r" + ((w >>> 12) & 15) + ", [pc, #" + (U ? "" : "-") + hx(im) + "] -> " + hx(BASE + a + 8 + (U ? im : -im)); }
  else if ((w & 0x0FFF0000) === 0x051F0000) { const U = (w >>> 23) & 1, im = w & 0xFFF; note = "LDR r" + ((w >>> 12) & 15) + ", [pc, #" + (U ? "" : "-") + hx(im) + "] -> " + hx(BASE + a + 8 + (U ? im : -im)); }
  else if ((w & 0x0C000000) === 0) note = "(data-proc)";
  console.log("  " + hx(a) + "  " + hx(w) + "  " + note);
}
