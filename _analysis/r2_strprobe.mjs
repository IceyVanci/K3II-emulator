
import fs from "node:fs";
const b = fs.readFileSync("_research/k3ii_decoded.bin");
const text = b.toString("latin1");
for (const k of ["CLKSTOP","IO_CHIPTOP","CHIPTOP","CLKSTOP_B","CLKSTOP_D","CLKSTOP_E","GPIO"]) {
  const hits = [];
  let i = 0;
  while ((i = text.indexOf(k, i)) >= 0) { hits.push(i); i++; }
  console.log(k + "  n=" + hits.length + "  first=" + hits.slice(0,8).map(x=>"0x"+(0x02000000+x).toString(16)).join(","));
}
