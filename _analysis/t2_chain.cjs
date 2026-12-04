
const fs=require('fs');
const b=fs.readFileSync('_research/k3ii_decoded.bin');
const BASE=0x02000000,N=b.length;
// build: target -> [caller pc]
const callers=new Map();
for(let o=0;o+4<=N;o+=4){
  const w=b.readUInt32LE(o);
  if(((w>>>25)&7)!==5)continue;
  let imm=w&0x00FFFFFF;if(imm&0x00800000)imm|=0xFF000000;
  const t=(BASE+o+8+(imm<<2))>>>0;
  if(!callers.has(t))callers.set(t,[]);
  callers.get(t).push(BASE+o);
}
function bfs(start,depth){
  let frontier=[start];const seen=new Set([start]);let paths=[[start]];
  const found=[];
  for(let d=0;d<depth;d++){
    const nf=[],np=[];
    for(let i=0;i<frontier.length;i++){
      const c=callers.get(frontier[i])||[];
      for(const x of c){ if(seen.has(x))continue; seen.add(x); nf.push(x); np.push(paths[i].concat([x])); }
    }
    if(nf.length===0)break;
    found.push(...nf.map((v,i)=>np[i]));
    frontier=nf;paths=np;
  }
  return found;
}
for(const s of [0x022E8128,0x022E7E74,0x02024434]){
  console.log('=== upward from 0x'+s.toString(16).toUpperCase());
  const r=bfs(s,5);
  const interesting=r.filter(p=>p[p.length-1]<0x02002000 || p[p.length-1]===0x022E6818);
  console.log('  total chains(depth5): '+r.length+'; chain hitting <0x02002000 or 0x022E6818: '+interesting.length);
  for(const p of r.slice(0,12)) console.log('   '+p.map(x=>'0x'+x.toString(16).toUpperCase()).join(' <- '));
}
// who calls 0x022E6818 ?
console.log('=== callers of 0x022E6818: '+(callers.get(0x022E6818)||[]).map(x=>'0x'+x.toString(16).toUpperCase()).join(','));
console.log('=== callers of 0x0207A120: '+(callers.get(0x0207A120)||[]).map(x=>'0x'+x.toString(16).toUpperCase()).join(','));
