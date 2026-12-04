import { dec } from "./r3_arm.mjs";
const hex=(n)=> "0x"+(n>>>0).toString(16).padStart(8,"0");
const lo=parseInt(process.argv[2],16), hi=parseInt(process.argv[3],16);
for(let a=lo;a<hi;a+=4){ const d=dec(a); console.log(hex(a)+"  "+d.text); }
