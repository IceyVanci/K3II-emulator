
const fs=require('fs');
const b=fs.readFileSync('_research/k3ii_decoded.bin');const BASE=0x02000000;const N=b.length;
function blTargets(lo,hi){const r=[];for(let a=lo;a<hi;a+=4){const w=b.readUInt32LE(a-BASE);if(((w>>>25)&7)===5){let imm=w&0x00FFFFFF;if(imm&0x00800000)imm|=0xFF000000;r.push({pc:a,t:(a+8+(imm<<2))>>>0,kind:((w>>>24)&0xF)===0x0B?'BL':'B'});}
  if((w&0x0F7F0000)===0x051F0000||(w===0xE12FFF1C)) r.push({pc:a,t:-1,kind:'BX_indirect'});}
  return r;}
console.log('boot A9 path 0x0200022C..0x02000420 branches:');
for(const x of blTargets(0x0200022C,0x02000420)) console.log('   0x'+x.pc.toString(16).toUpperCase()+' '+x.kind+' 0x'+(x.t<0?'indirect':x.t.toString(16).toUpperCase()));
// enclosing function start: nearest preceding epilogue
function prevEpi(a){for(let p=a-4;p>a-0x2000;p-=4){const w=b.readUInt32LE(p-BASE);
 if(w===0xE12FFF1E||(w&0x0FFF0000)===0x08BD0000||w===0xE1A0F00E||(w&0x0FFF0000)===0x08BD0000) return {a:p,w};}
 return null;}
const callers=new Map();
for(let o=0;o+4<=N;o+=4){const w=b.readUInt32LE(o);if(((w>>>25)&7)!==5)continue;let imm=w&0x00FFFFFF;if(imm&0x00800000)imm|=0xFF000000;const t=(BASE+o+8+(imm<<2))>>>0;if(!callers.has(t))callers.set(t,[]);callers.get(t).push(BASE+o);}
for(const a of [0x02024514,0x02024FEC,0x0207A120,0x022E7E74]){
  const e=prevEpi(a);
  const start=e?e.a+4:null;
  const c=start?(callers.get(start)||[]):[];
  console.log('0x'+a.toString(16).toUpperCase()+': prevEpilogue=0x'+(e?e.a.toString(16).toUpperCase():'none')+' => funcStart=0x'+(start?start.toString(16).toUpperCase():'?')+' callersOfStart='+(c.map(x=>'0x'+x.toString(16).toUpperCase()).join(',')||'none'));
}
