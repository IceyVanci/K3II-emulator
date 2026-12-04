
const fs=require('fs');
const b=fs.readFileSync('_research/k3ii_decoded.bin');const BASE=0x02000000;
function find32(v){const out=[];const t=Buffer.alloc(4);t.writeUInt32LE(v>>>0,0);let i=0;while(true){i=b.indexOf(t,i);if(i<0)break;out.push(BASE+i);i++;}return out;}
for(const t of [0x022E7E74,0x022E6818]) console.log('LE32 for 0x'+t.toString(16).toUpperCase()+': '+find32(t).map(x=>'0x'+x.toString(16).toUpperCase()).join(',')||'none');
// find prologue backwards from 0x022E7E74
const pro=[0xE92D4000,0xE92D4010,0xE92D4070,0xE92D4030,0xE92D40F0];
function findEntry(a){for(let p=a;p>a-0x400;p-=4){const w=b.readUInt32LE(p-BASE);if((w&0xFFFF0000)===0xE92D0000) return p;}return null;}
console.log('prologue before 0x22E7E74 -> 0x'+(findEntry(0x022E7E74)||0).toString(16).toUpperCase());
console.log('prologue before 0x22E8128 -> 0x'+(findEntry(0x022E8128)||0).toString(16).toUpperCase());
console.log('prologue before 0x22E6818 -> 0x'+(findEntry(0x022E6818)||0).toString(16).toUpperCase());
