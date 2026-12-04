
import fs from "node:fs";
const b = fs.readFileSync("_research/k1II_ext/k1II_v251_fwdc240b.bin");
const isP = c => c >= 0x20 && c <= 0x7e;
function dens(o,n=4096){ let c=0; for(let i=o;i<o+n&&i<b.length;i++) if(isP(b[i])) c++; return c/n; }
for (let o = 0x7ff000; o < 0x808000; o += 0x1000) console.log("0x"+o.toString(16)+" d="+dens(o).toFixed(3));
console.log("--- hexdump 0x803000..0x803200 ---");
for (let o=0x803000;o<0x803200;o+=16){ let l="",a=""; for(let j=0;j<16;j++){const c=b[o+j]; l+=c.toString(16).padStart(2,"0")+" "; a+=(isP(c)?String.fromCharCode(c):".");} console.log(o.toString(16)+"  "+l+" |"+a+"|"); }
