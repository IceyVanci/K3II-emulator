
const fs=require('fs');
const b=fs.readFileSync('_research/k3ii_decoded.bin');const BASE=0x02000000;const N=b.length;
// epilogues between two addrs
const epi=[];
for(let o=0x022E6818-BASE;o<0x022E7E74-BASE;o+=4){const w=b.readUInt32LE(o);
  if((w&0x0FFF0000)===0x08BD0000 && ((w>>>15)&1)&& (w&0x8000)) epi.push({a:BASE+o,w}); // ldmia sp!,{...,pc}
  if(w===0xE12FFF1E) epi.push({a:BASE+o,w,kind:'bx lr'});
  if(w===0xE1A0F00E) epi.push({a:BASE+o,w,kind:'mov pc,lr'});
}
console.log('epilogues in [0x022E6818,0x022E7E74): '+epi.length);
for(const e of epi) console.log('   0x'+e.a.toString(16).toUpperCase()+' 0x'+e.w.toString(16));
// callers BFS for 0x02024514, 0x02024FEC with callers map
const callers=new Map();
for(let o=0;o+4<=N;o+=4){const w=b.readUInt32LE(o);if(((w>>>25)&7)!==5)continue;let imm=w&0x00FFFFFF;if(imm&0x00800000)imm|=0xFF000000;const t=(BASE+o+8+(imm<<2))>>>0;if(!callers.has(t))callers.set(t,[]);callers.get(t).push(BASE+o);}
function up(s){const c=callers.get(s)||[];return c;}
for(const s of [0x02024514,0x02024FEC,0x0207A120]){
  console.log('callers(0x'+s.toString(16).toUpperCase()+')='+(callers.get(s)||[]).map(x=>'0x'+x.toString(16).toUpperCase()).join(',')||'none');
}
// 2-level up for 0x02024514 and 0x02024FEC
for(const s of [0x02024514,0x02024FEC]){
  const l1=callers.get(s)||[];
  for(const x of l1){const l2=callers.get(x)||[];console.log('  0x'+s.toString(16).toUpperCase()+' <- 0x'+x.toString(16).toUpperCase()+' <- '+(l2.map(y=>'0x'+y.toString(16).toUpperCase()).join(',')||'none'));}
}
