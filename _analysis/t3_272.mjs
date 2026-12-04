
import fs from "node:fs";
const b=fs.readFileSync("_research/k3ii_decoded.bin");
const BASE=0x02000000;
const hx=n=>"0x"+(n>>>0).toString(16).toUpperCase().padStart(8,"0");
const w=a=>b.readUInt32LE(a-BASE);
function offs(a,reg,n){const out=[];for(let k=(a-BASE)>>2;k<(a-BASE)/4+n;k++){const p=BASE+k*4,ins=b.readUInt32LE(k*4);
 if(((ins>>>25)&7)!==2)continue;const P=(ins>>>24)&1,U=(ins>>>23)&1,Rn=(ins>>>16)&15,imm=ins&0xFFF,L=(ins>>>20)&1,B=(ins>>>22)&1;
 if(!P||!U||Rn!==reg)continue;out.push(hx(p)+" "+(L?"ldr":"str")+(B?"b":"")+" r"+((ins>>>12)&15)+",[r"+reg+"+#"+hx(imm)+"]");}return out;}
const sites=[[0x0272C790,1,"0xF810277C"],[0x0272C7C4,1,"0xF81027BC"],[0x0272C7F8,1,"0xF81027FC"],[0x0272C828,1,"0xF8102730"],
 [0x0272CAE0,3,"0xF8102770"],[0x0272CD10,3,"0xF8102770b"],[0x0272CBA0,3,"0xF81027B0"],[0x0272CD84,3,"0xF81027B0b"],
 [0x0272CC40,3,"0xF81027F0"],[0x0272CDF8,3,"0xF81027F0b"]];
for(const [a,r,lbl] of sites){
  const ins=b.readUInt32LE((a-BASE));
  const tgt=(a+8+(((ins&0xFFF))*((ins>>>23&1)?1:-1)))>>>0;
  console.log("\n-- "+lbl+"  site "+hx(a)+" r"+r+"  lit="+hx(w(tgt))+" @"+hx(tgt));
  console.log("   "+offs(a,r,10).join("\n   "));
}
