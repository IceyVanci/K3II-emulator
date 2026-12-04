
const fs=require('fs');
const b=fs.readFileSync('_research/k3ii_decoded.bin');
const BASE=0x02000000,N=b.length;
function find32(v){const out=[];const t=Buffer.alloc(4);t.writeUInt32LE(v>>>0,0);let i=0;while(true){i=b.indexOf(t,i);if(i<0)break;out.push(BASE+i);i++;}return out;}
function scanArmBranch(target){const res=[];for(let o=0;o+4<=N;o+=4){const w=b.readUInt32LE(o);if(((w>>>25)&7)!==5)continue;let imm=w&0x00FFFFFF;if(imm&0x00800000)imm|=0xFF000000;const t=(BASE+o+8+(imm<<2))>>>0;if(t===target)res.push({pc:BASE+o,kind:((w>>>24)&0xF)===0x0B?'BL':'B ',cond:(w>>>28)&0xF});}return res;}
for(const t of [0x022E8128,0x02024434,0x0207A120]){
  const p=find32(t),br=scanArmBranch(t);
  console.log('target 0x'+t.toString(16).toUpperCase());
  console.log('  LE32 ptr occurrences: '+p.length+(p.length?' -> '+p.map(x=>'0x'+x.toString(16).toUpperCase()).join(', '):''));
  console.log('  ARM B/BL: '+br.length+(br.length?' -> '+br.map(x=>x.kind+'@0x'+x.pc.toString(16).toUpperCase()).join(', '):''));
}
