
import fs from "node:fs";
const a=process.argv.slice(2); const file=a[0]; const BASE=0x02000000;
const b=fs.readFileSync(file);
const names=["C32bitReloadTimerDriver","CCoreReloadTimerDriver","CGPTimerDriver","CPwmTimerInterruptDriver"];
const hex=(n,w=8)=>"0x"+(n>>>0).toString(16).padStart(w,"0");
for(const nm of names){
  const buf=Buffer.from(nm,"ascii");
  let p=-1; const hits=[];
  while((p=b.indexOf(buf,p+1))>=0){ hits.push(p); if(hits.length>8)break; }
  console.log("\n"+nm+"   literal occurrences: "+hits.length);
  for(const h of hits){
    const va=BASE+h;
    // find 4-byte pointers to this string (typeinfo name field)
    const pb=Buffer.alloc(4); pb.writeUInt32LE(va>>>0,0);
    let q=-1; const refs=[];
    while((q=b.indexOf(pb,q+1))>=0){ if((q&3)===0) refs.push(q); if(refs.length>10)break; }
    console.log("  "+hex(va)+"  (file 0x"+h.toString(16)+")  ptr-refs into image: "+refs.length+
      (refs.length? "  @ "+refs.slice(0,6).map(r=>hex(BASE+r)).join(" "):""));
    // dump 0x10 bytes around the string end to see what follows (padding/RTTI)
  }
}
