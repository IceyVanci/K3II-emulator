
const fs=require('fs');const b=fs.readFileSync('_research/k3ii_decoded.bin');const BASE=0x02000000;const N=b.length;
const callers=new Map();
for(let o=0;o+4<=N;o+=4){const w=b.readUInt32LE(o);if(((w>>>25)&7)!==5)continue;let imm=w&0x00FFFFFF;if(imm&0x00800000)imm|=0xFF000000;const t=(BASE+o+8+(imm<<2))>>>0;if(!callers.has(t))callers.set(t,[]);callers.get(t).push(BASE+o);}
function bfs(start,depth){let fr=[start];const seen=new Set([start]);let ps=[[start]];const out=[];
 for(let d=0;d<depth;d++){const nf=[],np=[];for(let i=0;i<fr.length;i++){for(const x of (callers.get(fr[i])||[])){if(seen.has(x))continue;seen.add(x);nf.push(x);np.push(ps[i].concat([x]));}}if(!nf.length)break;out.push(...np);fr=nf;ps=np;}
 return out;}
for(const s of [0x020244C0,0x02024FC8,0x022E7E34]){
  const r=bfs(s,4);
  console.log('### upward from 0x'+s.toString(16).toUpperCase()+' : '+r.length+' chains');
  for(const p of r) console.log('   '+p.map(x=>'0x'+x.toString(16).toUpperCase()).join(' <- '));
}
