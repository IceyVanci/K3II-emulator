
import fs from "node:fs";
const b = fs.readFileSync("_research/k3ii_decoded.bin");
const B = 0x02000000;
function dump(addr, n) {
  const o = addr - B;
  console.log("--- 0x" + addr.toString(16) + " ---");
  for (let i = 0; i < n; i += 16) {
    const row = [];
    for (let j = 0; j < 16; j += 4) row.push("0x" + b.readUInt32LE(o + i + j).toString(16).padStart(8, "0"));
    let s = ""; for (let j = 0; j < 16; j++) { const c = b[o+i+j]; s += (c >= 0x20 && c < 0x7f) ? String.fromCharCode(c) : "."; }
    console.log(" " + "0x" + (addr + i).toString(16).padStart(8,"0") + "  " + row.join(" ") + "  |" + s + "|");
  }
}
dump(0x02666540, 0xC0);
dump(0x020D1180, 0x60);
dump(0x020D1920, 0x60);
