// r3_refs.mjs - 对 DDR/PHY 窗口内的每个字面量，寻找 pc 相对 LDR 物化点，并解析其后的访问
import fs from "node:fs";
const BASE = 0x02000000;
const FILE = process.argv[2] || "_research/k3ii_decoded.bin";
const b = fs.readFileSync(FILE);
const hex = (n, k = 8) => "0x" + (n >>> 0).toString(16).padStart(k, "0");
const words = b.length >> 2;
const rd = (i) => b.readUInt32LE(i * 4);
const disp = (ins) => { const v = ins & 0xfff; return (ins >>> 23) & 1 ? v : -v; };

export function ldrLitSites(litAddr, span = 0x1000) {
  const out = [];
  const wl = (litAddr - BASE) >>> 2;
  for (let i = Math.max(0, wl - (span >> 2)); i < wl; i++) {
    const ins = rd(i);
    if ((ins & 0x0F7F0000) !== 0x051F0000 && (ins & 0x0F7F0000) !== 0x059F0000) continue;
    const pcv = (BASE + i * 4 + 8) >>> 0;
    if (((pcv + disp(ins)) >>> 0) === (litAddr >>> 0)) out.push(BASE + i * 4);
  }
  return out;
}

const WINS = [["DDR", 0x20050000, 0x20051000], ["PHY", 0x20060000, 0x20061000]];
for (const [name, lo, hi] of WINS) {
  for (let i = 0; i < words; i++) {
    const v = b.readUInt32LE(i * 4);
    if (v < lo || v >= hi) continue;
    const litAddr = BASE + i * 4;
    const refs = ldrLitSites(0x00000000 + litAddr, 0x1000);
    console.log(name + " off=" + hex(v - lo, 4) + "  lit=" + hex(litAddr) + "  refs=" + (refs.length ? refs.map(hex).join(",") : "无物化引用"));
  }
}
