
const fs=require('fs');const b=fs.readFileSync('_research/k3ii_decoded.bin');const BASE=0x02000000;const N=b.length;
function find32(v){const t=Buffer.alloc(4);t.writeUInt32LE(v>>>0,0);const o=[];let i=0;while(true){i=b.indexOf(t,i);if(i<0)break;o.push(BASE+i);i++;}return o;}
const callers=new Map();
for(let o=0;o+4<=N;o+=4){const w=b.readUInt32LE(o);if(((w>>>25)&7)!==5)continue;let imm=w&0x00FFFFFF;if(imm&0x00800000)imm|=0xFF000000;const t=(BASE+o+8+(imm<<2))>>>0;if(!callers.has(t))callers.set(t,[]);callers.get(t).push(BASE+o);}
for(const t of [0x022E7E48,0x022E7E4C]){
  console.log('0x'+t.toString(16).toUpperCase()+' ARM B/BL callers: '+((callers.get(t)||[]).map(x=>'0x'+x.toString(16).toUpperCase()).join(', ')||'NONE')+' | LE32 ptr: '+(find32(t).map(x=>'0x'+x.toString(16).toUpperCase()).join(', ')||'NONE'));
}
