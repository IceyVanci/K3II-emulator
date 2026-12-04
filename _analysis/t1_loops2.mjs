
import fs from "node:fs";
const a=process.argv.slice(2); const file=a[0];
const BASE=0x02000000, MIN=0xE0000000, MAXBACK=0x100;
const b=fs.readFileSync(file); const W=b.length>>2; const rd=(i)=>b.readUInt32LE(i*4);
const hex=(n,w=8)=>"0x"+(n>>>0).toString(16).padStart(w,"0");
const R=(n)=>(n===13?"sp":n===14?"lr":n===15?"pc":"r"+n);
function memop(w){const cls=(w>>>26)&3;
 if(cls===1){const I=(w>>>25)&1;if(I)return null;const P=(w>>>24)&1,U=(w>>>23)&1,B=(w>>>22)&1,L=(w>>>20)&1;
  const rn=(w>>>16)&15;if(rn===15||!P)return null;return {rn,off:(U?(w&0xFFF):-(w&0xFFF)),L,width:B?8:32};}
 return null;}
const res=[];
for(let i=2;i<W;i++){const w=rd(i);
 if(((w>>>25)&7)!==5)continue;
 const cond=w>>>28; if(cond===0xF)continue;
 let off=(w&0xFFFFFF)<<2; if(off&0x02000000) off|=0xFC000000;
 if(off>=0)continue;                       // backward only
 const back=(-off)>>>0; if(back>MAXBACK)continue;
 const ti=i-(back>>>2); if(ti<1)continue;
 let base=null,br=-1,loadAt=-1,readAt=-1,readOff=0,cmpAt=-1;
 for(let k=ti;k<i;k++){const w2=rd(k);
  if((w2&0x0F7F0000)===0x051F0000){const U=(w2>>>23)&1,imm=w2&0xFFF;
   const idx=(((BASE+k*4+8+(U?imm:-imm))>>>0)-BASE)>>>2;
   if(idx>0&&idx<W){const v=rd(idx)>>>0; if(v>=MIN){base=v;br=(w2>>>12)&15;loadAt=k;}}continue;}
  if(base!==null){const m=memop(w2);
   if(m&&m.rn===br&&m.L&&readAt<0){readAt=k;readOff=m.off;}
   if(((w2>>>26)&3)===0&&((w2>>>21)&0xF)===0xA&&readAt>=0&&cmpAt<0)cmpAt=k;}
 }
 if(base!==null&&readAt>=0) res.push({loop:hex(BASE+ti*4),br:hex(BASE+i*4),cond:cond.toString(16),base:hex(base),reg:R(br),load:hex(BASE+loadAt*4),read:hex(BASE+readAt*4),off:hex(((readOff%0x1000)+0x1000)%0x1000,3),cmp:cmpAt>=0?hex(BASE+cmpAt*4):"-"});
}
console.log("loops(<=0x100 back) with high-base literal + read: "+res.length);
const only=res.filter(r=>r.off==="0x000"||r.off==="0x004");
console.log("-- offset 0x000/0x004 loops: "+only.length);
for(const r of only) console.log(" loop "+r.loop+" br "+r.br+" c"+r.cond+" base "+r.base+" "+r.reg+" ldr "+r.load+"  R["+r.off+"] @"+r.read+"  cmp@"+r.cmp);
