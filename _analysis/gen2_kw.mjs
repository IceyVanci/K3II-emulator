
import fs from "node:fs";
const FILES = [["k1II","_research/k1II_ext/k1II_v251_fwdc240b.bin"],["k3III","_research/k3III_ext/k3III_v220_fwdc233b.bin"]];
const isP = c => c >= 0x20 && c <= 0x7e;
function seededShuffle(b,seed){ const a=Uint8Array.from(b); let s=seed>>>0; const rnd=()=>{ s^=s<<13; s>>>=0; s^=s>>>17; s^=s<<5; s>>>=0; return s; };
  for(let i=a.length-1;i>0;i--){ const j=rnd()%(i+1); const t=a[i]; a[i]=a[j]; a[j]=t; } return a; }
function holeMatch(buf,pat,maxHole){ // greedy: at each start, consume pat; a non-printable byte may be skipped as a hole
  const L=pat.length, n=buf.length; let cnt=0;
  for(let o=0;o+L<=n;o++){
    if(buf[o]!==pat.charCodeAt(0)) continue;
    let k=0,q=0,h=0,ok=false;
    while(k<L){ const c=buf[o+q];
      if(c===pat.charCodeAt(k)){k++;q++;}
      else if(h<maxHole && !isP(c)){h++;q++;}
      else break; }
    if(k===L) cnt++;
  }
  return cnt;
}
const OUT={};
for (const [key,path] of FILES) {
  const b = fs.readFileSync(path); const sh = seededShuffle(b, 0xC0FFEE ^ b.length);
  const KW=["Copyright","opyrigh","PENTAX","RICOH","Driver","Service","Manager","LCD","Backlight","MENU","BUTTON","DIAL","TOUCH","MMC","FAT","JPEG","RAW","Bayer","WLAN","Bluetooth","Linux","kernel","/dev/","partition","eeprom","EEPROM","I2C","SPI","UART","GPIO","DMA","Timer","sensor","FAT32","ext4","EXT4","mount","console","bootargs","rootfs","initramfs","busybox","DTB","dts","compatible","/proc/device-tree","/sys/","0x","_REG_","_reg_","MMIO","interrupt","IRQ","reset"];
  const rows = KW.map(kw=>{ const e=holeMatch(b,kw,0), h1=holeMatch(b,kw,1), h2=holeMatch(b,kw,2);
    const ce=holeMatch(sh,kw,0), c1=holeMatch(sh,kw,1), c2=holeMatch(sh,kw,2);
    return {kw,e,h1,h2,ce,c1,c2}; }).filter(r=>r.e||r.h1||r.h2||r.ce||r.c1||r.c2);
  console.log("=== "+key+"  keyword: exact / hole1 / hole2  ||  shuffled-control exact / hole1 / hole2");
  for (const r of rows) console.log("   "+r.kw.padEnd(18)+r.e.toString().padStart(5)+r.h1.toString().padStart(6)+r.h2.toString().padStart(6)+"   ||"+String(r.ce).padStart(6)+String(r.c1).padStart(7)+String(r.c2).padStart(7));
  OUT[key]=rows;
}
fs.writeFileSync("_analysis/gen2_kw.json", JSON.stringify(OUT,null,1));
