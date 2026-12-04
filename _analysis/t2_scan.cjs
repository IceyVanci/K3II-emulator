
const fs=require('fs');
const b=fs.readFileSync('_research/k3ii_decoded.bin');
const BASE=0x02000000;
const N=b.length;
function off(a){return a-BASE;}
// find all 4-byte LE occurrences of a value
function find32(v){
  const out=[];const t=Buffer.alloc(4);t.writeUInt32LE(v>>>0,0);
  let i=0;
  while(true){i=b.indexOf(t,i);if(i<0)break;out.push(BASE+i);i++;}
  return out;
}
function isCode(a){
  // heuristic: previous 4 bytes not a plausible pointer into image? just report
  return true;
}
const targets=[0x022EC3A4,0x022EC3BC,0x022EC348,0x0202854C,0x02028564];
for(const t of targets){
  const hits=find32(t);
  console.log('LE32 hits for 0x'+t.toString(16).toUpperCase()+': '+hits.length);
  for(const h of hits.slice(0,20)) console.log('   at 0x'+h.toString(16).toUpperCase());
}
// ARM BL/B scan for target
function armBranchTargets(w,pc){
  const op=(w>>>25)&7;
  if(op===5){ // B/BL imm24
    let imm=w&0x00FFFFFF; if(imm&0x00800000) imm|=0xFF000000;
    return [(pc+8+(imm<<2))>>>0];
  }
  return null;
}
function scanArmBranch(target){
  const res=[];
  for(let o=0;o+4<=N;o+=4){
    const w=b.readUInt32LE(o);
    const pc=BASE+o;
    const t=armBranchTargets(w,pc);
    if(t&&t[0]===target){
      const kind=((w>>>24)&0xF)===0x0B?'BL':'B ';
      let cond=(w>>>28)&0xF;
      res.push({pc,kind,cond,word:w});
    }
  }
  return res;
}
for(const t of [0x022EC3A4]){
  const r=scanArmBranch(t);
  console.log('ARM B/BL to 0x'+t.toString(16).toUpperCase()+': '+r.length);
  for(const x of r) console.log('   0x'+x.pc.toString(16).toUpperCase()+' '+x.kind+' cond='+x.cond.toString(16)+' word=0x'+x.word.toString(16));
}
