
import fs from "node:fs";
const OUT = {};
const FILES = [["k1II","_research/k1II_ext/k1II_v251_fwdc240b.bin"],["k3III","_research/k3III_ext/k3III_v220_fwdc233b.bin"]];
const isP = c => c >= 0x20 && c <= 0x7e;
const isP1 = c => (c >= 0x20 && c <= 0x7e) || c >= 0xa0;
function entropy(b){ const c=new Float64Array(256); for(let i=0;i<b.length;i++)c[b[i]]++; let h=0; for(const v of c) if(v){const p=v/b.length; h-=p*Math.log2(p);} return h; }
function scanRuns(b,minLen,pred){ const out=[]; const n=b.length; let i=0;
  while(i<n){ if(!pred(b[i])){i++;continue;} let j=i; while(j<n&&pred(b[j]))j++; if(j-i>=minLen) out.push([i,j]); i=j; } return out; }
// greedy stitch: merge consecutive runs separated by a gap of 1..maxGap non-printable bytes
function stitchScan(b,minLen,maxGap){
  const out=[]; const n=b.length; let i=0;
  while(i<n){ if(!isP(b[i])){i++;continue;}
    const st=i; let j=i, joins=0;
    for(;;){ while(j<n&&isP(b[j]))j++;
      let g=0,k=j; while(k<n&&!isP(b[k])){k++;g++;if(g>maxGap)break;}
      if(k<n&&g<=maxGap&&g>0){ joins++; j=k; continue; } break; }
    if(j-st>=minLen) out.push({off:st,len:j-st,joins});
    i=(j>i)?j:i+1; }
  return out;
}
function seededShuffle(b,seed){ const a=Uint8Array.from(b); let s=seed>>>0; const rnd=()=>{ s^=s<<13; s>>>=0; s^=s>>>17; s^=s<<5; s>>>=0; return s; };
  for(let i=a.length-1;i>0;i--){ const j=rnd()%(i+1); const t=a[i]; a[i]=a[j]; a[j]=t; } return a; }

const CATS = {
  driver: /C[A-Z][A-Za-z0-9_]{2,34}(Driver|Manager|Service|Factory|Control|Info|Data|Base|Task|Handler)/,
  driverBroad: /[A-Z][A-Za-z0-9_]{2,}(Driver|Manager|Service|Controller|Adapter|Device|Drv|Mgr)/,
  display: /\b(LCD|LCDC|DST|VGlite|vg_lite|VG_|Panel|PANEL|BackLight|Backlight|BACKLIGHT|MENU|Menu|menu|BUTTON|Button|button|DIAL|Dial|dial|TOUCH|Touch|Graphic|GRAPHIC|Framebuffer|framebuffer)/,
  storage: /\b(MMC|eMMC|SDIO|SDHC|SDXC|EXT[234]|ext[234]|FAT|Fat|fat|ADJ|BIN|PARTITION|Partition|mount|Mount)/,
  image: /\b(DSP|JPEG|Jpeg|jpeg|RAW|Raw|Bayer|BAYER|AF|AE|AWB|ISP|CMOS|CCD|Sensor|SENSOR)\b/,
  net: /(WLAN|WiFi|Wi-Fi|WIFI|Bluetooth|BlueTooth|BLUETOOTH|BT[_ ]|802\.11|wpa_)/,
};
for (const [key,path] of FILES) {
  const b = fs.readFileSync(path);
  const R = { size:b.length, entropy:+entropy(b).toFixed(4) };
  // --- 4KiB density
  const BS=4096, dens=[]; for(let o=0;o<b.length;o+=BS){ const e=Math.min(o+BS,b.length); let c=0; for(let i=o;i<e;i++) if(isP(b[i]))c++; dens.push([c/(e-o),o]); }
  const ds=dens.map(x=>x[0]).sort((x,y)=>x-y);
  R.density = { blocks:dens.length, min:+ds[0].toFixed(4), p50:+ds[(ds.length/2)|0].toFixed(4), p99:+ds[Math.floor(ds.length*0.99)].toFixed(4), max:+ds[ds.length-1].toFixed(4),
                gt045: ds.filter(v=>v>0.45).length, gt055: ds.filter(v=>v>0.55).length, gt08: ds.filter(v=>v>0.8).length };
  // --- baseline strings
  const S = scanRuns(b,8,isP);
  let tot=0; for(const [i,j] of S) tot += j-i;
  const strs = S.map(([i,j])=>b.toString("latin1",i,j));
  const uniq = new Set(strs);
  const longest = S.reduce((a,c)=> (c[1]-c[0])>(a[1]-a[0])?c:a, [0,8]);
  R.strings8 = { n:S.length, totalChars:tot, distinct:uniq.size, longestLen:longest[1]-longest[0], longestOff:longest[0], longestStr:b.toString("latin1",longest[0],Math.min(longest[1],longest[0]+200)) };
  R.strings8Latin1 = (()=>{ const A=scanRuns(b,8,isP1); let t=0; for(const [i,j] of A) t+=j-i; return { n:A.length, totalChars:t }; })();
  const lenDist = {}; for(const [i,j] of S){ const L=j-i; const bucket = L<16?"8-15":L<32?"16-31":L<64?"32-63":L<128?"64-127":"128+"; lenDist[bucket]=(lenDist[bucket]||0)+1; }
  R.lenDist = lenDist;
  // --- categories (distinct + occurrences)
  R.cats = {};
  for (const [cn, re] of Object.entries(CATS)) {
    const hits = new Map();
    for (const s of strs) { const m = s.match(re); if (m) { const k = m[0]; hits.set(k,(hits.get(k)||0)+1); } }
    const arr = [...hits.entries()].sort((a,c)=>c[1]-a[1]);
    R.cats[cn] = { distinctKeys: arr.length, distinctStrings: [...hits.values()].reduce((a,c)=>a+c,0), samples: arr.slice(0,5).map(([k,v])=>k+" x"+v), all: arr.length<=60? arr.map(([k,v])=>k) : null };
  }
  // --- stitching variants + control
  R.stitch = {};
  for (const g of [1,2]) { const st = stitchScan(b,8,g); let t=0,mx=0;
    for(const s of st){ t+=s.len; if(s.len>mx)mx=s.len; }
    R.stitch["gap"+g] = { n:st.length, totalChars:t, longest:mx, meanLen:+(t/st.length).toFixed(2) }; }
  const st2 = stitchScan(b,8,2);
  R.stitch.longestSample = st2.slice().sort((a,c)=>c.len-a.len).slice(0,5).map(s=>b.toString("latin1",s.off,Math.min(s.off+s.len,s.off+160)));
  // control
  const sh = seededShuffle(b, 0xC0FFEE ^ b.length);
  const shS = scanRuns(sh,8,isP); let shT=0; for(const [i,j] of shS) shT+=j-i;
  const shSt = stitchScan(sh,8,2); let shStT=0, shMx=0; for(const s of shSt){ shStT+=s.len; if(s.len>shMx)shMx=s.len; }
  R.control = { baselineN:shS.length, baselineChars:shT, stitchedN:shSt.length, stitchedChars:shStT, longest:shMx };
  // --- anchored keyword repair test
  const KW = ["Copyright","PENTAX","Pentax","Ricoh","RICOH","Driver","driver","Manager","Service","LCD","Backlight","backlight","MENU","BUTTON","DIAL","TOUCH","MMC","FAT","JPEG","RAW","Bayer","AF","AE","WLAN","Bluetooth","Linux","linux","kernel","/dev/","/proc/","console=","partition","mount","sensor","image","buffer","error","failed","invalid","version","VER","FLASH","flash","eeprom","EEPROM","I2C","SPI","UART","GPIO","DMA","timer","Timer"];
  function countExact(buf,pat){ let n=0,i=0; while((i=buf.indexOf(pat,i,"latin1"))>=0){n++;i++;} return n; }
  function countHoles(buf,pat,maxHole){ // allow up to maxHole non-printable bytes at any interior positions
    const L=pat.length; let n=0;
    outer: for(let o=0;o+L+maxHole<=buf.length;o++){
      let k=0,holes=0,missing=0;
      for(let q=0;q<L+maxHole && k<L;q++){ const c=buf[o+q]; if(c===pat.charCodeAt(k)){k++;} else if(!isP(c)&&holes<maxHole){holes++;} else {continue outer;} if(q>=L+holes){break;} }
      if(k===L) n++;
    }
    return n;
  }
  R.kw = KW.map(kw=>{ const e=countExact(b,kw); const h1=countHoles(b,kw,1); const se=countExact(sh,kw); return {kw, exact:e, hole1:h1, ctrlExact:se}; }).filter(x=>x.exact>0||x.hole1>0||x.ctrlExact>0);
  OUT[key]=R;
}
fs.writeFileSync("_analysis/gen2_salvage.json", JSON.stringify(OUT,null,1));
for (const [k,R] of Object.entries(OUT)) {
  console.log("=== "+k+" size="+R.size+" entropy="+R.entropy);
  console.log("  density4K: "+JSON.stringify(R.density));
  console.log("  strings>=8: n="+R.strings8.n+" totalChars="+R.strings8.totalChars+" distinct="+R.strings8.distinct+" longest="+R.strings8.longestLen+"@"+"0x"+R.strings8.longestOff.toString(16));
  console.log("  latin1ext: "+JSON.stringify(R.strings8Latin1));
  console.log("  lenDist: "+JSON.stringify(R.lenDist));
  console.log("  cats: "+Object.entries(R.cats).map(([c,v])=>c+"="+v.distinctKeys+"k/"+v.distinctStrings+"s").join(" "));
  console.log("  stitch: "+JSON.stringify(R.stitch.gap1)+" "+JSON.stringify(R.stitch.gap2));
  console.log("  control(shuffle): "+JSON.stringify(R.control));
  console.log("  kw: "+R.kw.map(x=>x.kw+"(e"+x.exact+"/h"+x.hole1+"/c"+x.ctrlExact+")").join(" "));
}
