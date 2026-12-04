
import fs from "node:fs";
const a=process.argv.slice(2);
const file=a[0]; const gi=(n,d)=>{const i=a.indexOf(n);return i>=0?parseInt(a[i+1],16):d;};
const BASE=gi("--base",0x02000000), MIN=gi("--min",0xE0000000);
const b=fs.readFileSync(file); const W=b.length>>2; const rd=(i)=>b.readUInt32LE(i*4);
const hex=(n,w=8)=>"0x"+(n>>>0).toString(16).padStart(w,"0");
const R=(n)=>(n===13?"sp":n===14?"lr":n===15?"pc":"r"+n);
function memop(w){const cls=(w>>>26)&3;
 if(cls===1){const I=(w>>>25)&1;if(I)return null;const P=(w>>>24)&1,U=(w>>>23)&1,B=(w>>>22)&1,L=(w>>>20)&1;
  const rn=(w>>>16)&15;if(rn===15||!P)return null;const imm=w&0xFFF;
  return {rn,off:(U?imm:-imm),L,width:B?8:32};}
 return null;}
const out=[];
for(let i=1;i<W;i++){const w=rd(i);
 if(((w>>>25)&7)!==5)continue;             // B / BL
 const cond=(w>>>28);
 if(cond===0xE||cond===0xF){} 
 let off=(w&0xFFFFFF)<<2; if(off&0x02000000) off|=0xFC000000;
 const tgt=((BASE+i*4+8+off)>>>0);
 if(tgt>=BASE+i*4)continue;                // backward only
 const ti=(tgt-BASE)>>>2; if(tgt<BASE||ti>=i)continue;
 // inside loop: find literal loads of high addresses, then mem reads/writes on that reg
 let base=null,bat=0,bload=-1;
 for(let k=ti;k<i;k++){const w2=rd(k);
  if((w2&0x0F7F0000)===0x051F0000){const U=(w2>>>23)&1,imm=w2&0xFFF;
   const la=((BASE+k*4+8+(U?imm:-imm))>>>0);const idx=(la-BASE)>>>2;
   if(la>=BASE&&idx<W){const v=rd(idx)>>>0; if(v>=MIN){base=v;bat=BASE+k*4;bload=k;}}}
  else{const m=memop(w2); if(m&&base!==null&&m.rn===((rd(bload)>>>12)&15)&&out.length<4000)
    out.push({loop:hex(tgt),br:hex(BASE+i*4),cond:cond.toString(16),base:hex(base),load:hex(bat),at:hex(BASE+k*4),off:hex(m.off,3),op:m.L?"R":"W"});}
 }
}
console.log("loop-body peripheral accesses: "+out.length);
const seen=new Set();
for(const o of out){const k=o.loop+o.base+o.off+o.op; if(seen.has(k))continue; seen.add(k);
 console.log(" loop "+o.loop+" (br "+o.br+" cond="+o.cond+")  base "+o.base+" @ldr "+o.load+"  "+o.op+" [+"+o.off+"] at "+o.at);}
