
const fs=require('fs');const b=fs.readFileSync('_research/k3ii_decoded.bin');const BASE=0x02000000;const N=b.length;
const callers=new Map();
for(let o=0;o+4<=N;o+=4){const w=b.readUInt32LE(o);if(((w>>>25)&7)!==5)continue;let imm=w&0x00FFFFFF;if(imm&0x00800000)imm|=0xFF000000;const t=(BASE+o+8+(imm<<2))>>>0;if(!callers.has(t))callers.set(t,[]);callers.get(t).push(BASE+o);}
function prevEpi(a){for(let p=a-4;p>a-0x2000;p-=4){const w=b.readUInt32LE(p-BASE);if(w===0xE12FFF1E||(w&0x0FFF0000)===0x08BD0000||w===0xE1A0F00E) return {a:p,w};}return null;}
const out=[];
for(const a of [0x02021B64,0x02025518,0x02025B38,0x020405A4]){
  const e=prevEpi(a);const s=e?e.a+4:null;const c=s?(callers.get(s)||[]):[];
  out.push('0x'+a.toString(16).toUpperCase()+' inFunc=0x'+(s?s.toString(16).toUpperCase():'?')+' callersOfFunc='+(c.map(x=>'0x'+x.toString(16).toUpperCase()).join(',')||'none'));
}
console.log(out.join('\n'));
