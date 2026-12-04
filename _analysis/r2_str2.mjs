
import fs from "node:fs";
const b = fs.readFileSync("_research/k3ii_decoded.bin");
const B = 0x02000000;
function s(a, n) { const o=a-B; let t=""; for (let i=0;i<n;i++){const c=b[o+i]; t += (c>=0x20&&c<0x7f)?String.fromCharCode(c):".";} return t; }
for (const a of [0x026663f8, 0x02666434, 0x02666468, 0x02666464]) console.log("0x"+a.toString(16)+"  |"+s(a,72)+"|");
console.log("---");
const v = b.readUInt32LE(0x02666464 - B); console.log("literal@0x02666464 = 0x"+v.toString(16));
