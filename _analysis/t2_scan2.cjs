
const fs=require('fs');
const b=fs.readFileSync('_research/k3ii_decoded.bin');
const BASE=0x02000000,N=b.length;
function scanArmBranch(target){
  const res=[];
  for(let o=0;o+4<=N;o+=4){
    const w=b.readUInt32LE(o);
    if(((w>>>25)&7)!==5)continue;
    let imm=w&0x00FFFFFF; if(imm&0x00800000) imm|=0xFF000000;
    const t=(BASE+o+8+(imm<<2))>>>0;
    if(t===target) res.push({pc:BASE+o,kind:((w>>>24)&0xF)===0x0B?'BL':'B ',cond:(w>>>28)&0xF,word:w});
  }
  return res;
}
for(const t of [0x0202854C,0x02028564]){
  const r=scanArmBranch(t);
  console.log('ARM B/BL to 0x'+t.toString(16).toUpperCase()+': '+r.length);
  for(const x of r)console.log('   0x'+x.pc.toString(16).toUpperCase()+' '+x.kind+' cond=0x'+x.cond.toString(16)+' w=0x'+x.word.toString(16));
}
// Thumb BL scan (32-bit BL/BLX): first halfword 11110 S imm10, second 11 J1 1 J2 imm11 (BL) 
function scanThumbBL(target){
  const res=[];
  for(let o=0;o+4<=N;o+=2){
    const h1=b.readUInt16LE(o),h2=b.readUInt16LE(o+2);
    if((h1&0xF800)!==0xF000) continue;
    if((h2&0xD000)!==0xD000 && (h2&0xD000)!==0xC000) continue;
    const S=(h1>>>10)&1,I1=(h2>>>13)&1,I2=(h2>>>11)&1,imm10=h1&0x3FF,imm11=h2&0x7FF;
    const J1=((~I1)&1)^S, J2=((~I2)&1)^S;
    let imm=((S<<24)|(J1<<23)|(J2<<22)|(imm10<<12)|(imm11<<1))|0;
    const pc=BASE+o+4;
    const t=(pc+imm)>>>0;
    if(t===target) res.push({pc:BASE+o,h1,h2,isBLX:(h2&0xD000)===0xC000});
  }
  return res;
}
for(const t of [0x022EC3A4,0x0202854C,0x02028564]){
  const r=scanThumbBL(t);
  console.log('THUMB BL to 0x'+t.toString(16).toUpperCase()+': '+r.length);
  for(const x of r.slice(0,10))console.log('   0x'+x.pc.toString(16).toUpperCase()+' h1=0x'+x.h1.toString(16)+' h2=0x'+x.h2.toString(16)+(x.isBLX?' BLX':''));
}
// MOVW/MOVT scans
function movwImm16(w){ if((w&0x0FF00000)!==0x03000000)return null; const imm4=(w>>>16)&0xF,rd=(w>>>12)&0xF,imm12=w&0xFFF; if(((w>>>20)&0xF)!==0)return null; return {rd,imm16:(imm4<<12)|imm12};}
function movtImm16(w){ if((w&0x0FF00000)!==0x03400000)return null; const imm4=(w>>>16)&0xF,rd=(w>>>12)&0xF,imm12=w&0xFFF; return {rd,imm16:(imm4<<12)|imm12};}
for(const tgt of [0x022EC3A4,0x022EC3BC]){
  const lo=tgt&0xFFFF, hi=(tgt>>>16)&0xFFFF;
  const w1=[],w2=[];
  for(let o=0;o+4<=N;o+=4){
    const w=b.readUInt32LE(o);
    const m1=movwImm16(w); if(m1&&m1.imm16===lo) w1.push({pc:BASE+o,rd:m1.rd});
    const m2=movtImm16(w); if(m2&&m2.imm16===hi) w2.push({pc:BASE+o,rd:m2.rd});
  }
  console.log('MOVW imm16=0x'+lo.toString(16)+' count='+w1.length+' ; MOVT imm16=0x'+hi.toString(16)+' count='+w2.length);
  // near pairs same rd within 8 instrs
  for(const a of w1) for(const c of w2) if(a.rd===c.rd && Math.abs(c.pc-a.pc)<=32) console.log('   PAIR movw@0x'+a.pc.toString(16).toUpperCase()+' movt@0x'+c.pc.toString(16).toUpperCase()+' rd=r'+a.rd);
}
