
import fs from "node:fs";
const isP = c => c >= 0x20 && c <= 0x7e;
const hex = (b,o,n)=>{ let out=""; for(let i=o;i<o+n;i+=16){ let l="",a=""; for(let j=0;j<16;j++){const c=b[i+j]; l+=c.toString(16).padStart(2,"0")+" "; a+=(isP(c)?String.fromCharCode(c):".");} out+=i.toString(16)+"  "+l+" |"+a+"|\n";} return out; };
const k1 = fs.readFileSync("_research/k1II_ext/k1II_v251_fwdc240b.bin");
console.log("--- k1II hexdump 0x801ff0..0x8020b0 ---"); console.log(hex(k1,0x801ff0,0xc0));
// count symbol-table entries: /,   0x[0-9a-f]{8}/ literal
for (const [k,p] of [["k1II","_research/k1II_ext/k1II_v251_fwdc240b.bin"],["k3III","_research/k3III_ext/k3III_v220_fwdc233b.bin"]]) {
  const b = fs.readFileSync(p); const s = b.toString("latin1");
  const re = /,\s+0x([0-9a-f]{8})/g; const m = []; let x;
  while ((x = re.exec(s)) !== null) m.push({ off: x.index, v: x[1] });
  console.log("=== " + k + " lines matching ',   0xHEX8': " + m.length);
  if (m.length) {
    const offs = m.map(e=>e.off);
    console.log("   first=" + offs[0] + " last=" + offs[offs.length-1] + " span=" + (offs[offs.length-1]-offs[0]));
    // clusters
    const cl = []; let st = offs[0], prev = offs[0], cnt = 1;
    for (let i=1;i<offs.length;i++){ if (offs[i]-prev > 4096) { cl.push([st,prev,cnt]); st=offs[i]; cnt=0;} prev=offs[i]; cnt++; }
    cl.push([st,prev,cnt]);
    console.log("   clusters(>4KiB gap): " + cl.length + " -> " + cl.slice(0,6).map(([a,c2,n])=>"0x"+a.toString(16)+"..0x"+c2.toString(16)+" n="+n).join(" | "));
    // sample names
    const names = [];
    for (const e of m.slice(0,8)) { const s2 = s.slice(e.off-30, e.off+12).replace(/\r/g,"\\r").replace(/\n/g,"\\n"); names.push(JSON.stringify(s2)); }
    console.log("   sample context: " + names.join(" ; "));
  }
}
