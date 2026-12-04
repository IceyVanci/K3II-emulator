
import fs from "node:fs";
const b = fs.readFileSync("_research/k3ii_decoded.bin");
const B = 0x02000000;
const hx = (n) => "0x" + (n >>> 0).toString(16).padStart(8, "0");
function pool(start, n) {
  console.log("--- literal pool @ " + hx(start) + " ---");
  for (let i = 0; i < n; i++) {
    const v = b.readUInt32LE(start - B + i*4);
    console.log("  " + hx(start + i*4) + "  " + hx(v));
  }
}
pool(0x0202121c, 40);
pool(0x0200c404, 4);
