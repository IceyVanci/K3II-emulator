
import fs from "node:fs";
const b = fs.readFileSync("_research/k3ii_decoded.bin");
const B = 0x02000000;
const hx = (n) => "0x" + (n >>> 0).toString(16).padStart(8, "0");
const set = new Set();
for (let a = 0x020210d0; a <= 0x02021300; a += 4) { const v = b.readUInt32LE(a - B); if (v >= 0xd0002000 && v < 0xd0003000) set.add(v); }
const arr = [...set].sort((x,y)=>x-y);
console.log("distinct=" + arr.length + "  min=" + hx(arr[0]) + "  max=" + hx(arr[arr.length-1]));
let ranges = [], s = arr[0], p = arr[0];
for (const v of arr.slice(1)) { if (v === p + 4) { p = v; } else { ranges.push([s,p]); s = v; p = v; } }
ranges.push([s,p]);
console.log("ranges: " + ranges.map(([x,y]) => hx(x-0xd0002000) + ".." + (x===y ? "" : hx(y-0xd0002000))).join(", "));
// descending check
let desc = 0; for (let i=1;i<arr.length;i++) if (arr[i] < arr[i-1]) desc++;
console.log("ordered ascending in table? " + (desc === 0));
