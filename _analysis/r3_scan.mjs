// r3_scan.mjs - scan literal pool words in DDR/PHY windows, resolve pc-relative LDR sites
import fs from "node:fs";
import { dec } from "./r3_arm.mjs";
const BASE = 0x02000000;
const FILE = process.argv[2] || "_research/k3ii_decoded.bin";
const b = fs.readFileSync(FILE);
const hex = (n) => "0x" + (n >>> 0).toString(16).padStart(8, "0");
const words = b.length >> 2;

function scanWin(lo, hi, label) {
  const hits = [];
  for (let i = 0; i < words; i++) {
    const v = b.readUInt32LE(i * 4);
    if (v >= lo && v < hi) hits.push({ i, v, addr: BASE + i * 4 });
  }
  console.log("== " + label + " 范围 [" + hex(lo) + "," + hex(hi) + ") 字面量出现 " + hits.length + " 次");
  const byOff = new Map();
  for (const h of hits) {
    const off = h.v - lo;
    if (!byOff.has(off)) byOff.set(off, []);
    byOff.get(off).push(h);
  }
  for (const off of [...byOff.keys()].sort((a, z) => a - z)) {
    const arr = byOff.get(off);
    console.log("  偏移 " + hex(off, 4) + " (" + off + ")  x" + arr.length + "  字面量地址: " + arr.map((x) => hex(x.addr)).join(" "));
  }
  return hits;
}
scanWin(0x20050000, 0x20051000, "DDR 控制器");
console.log("");
scanWin(0x20060000, 0x20061000, "DDR-PHY");
