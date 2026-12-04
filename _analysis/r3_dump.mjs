import { dec } from "./r3_arm.mjs";
import fs from "node:fs";
const BASE=0x02000000; const hex=(n)=> "0x"+(n>>>0).toString(16).padStart(8,"0");
const sites=[0x02020A70,0x02151090,0x022E7194,0x024CACC8,0x02020AA0,0x021510C0,0x022E71B8];
for(const s of sites){
  console.log("\n######## ref site "+hex(s)+"  (指令 "+(s-0x40)+" .. "+(s+0x40)+")");
  for(let a=s-0x40;a<=s+0x30;a+=4){
    const d=dec(a);
    console.log("  "+hex(a)+(a===s?" *":"  ")+"  "+d.text+"   ["+d.kind+"]");
  }
}
