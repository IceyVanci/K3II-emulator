
import fs from "node:fs";
const isP = c => c >= 0x20 && c <= 0x7e;
const ctx=(b,o,pre,post)=>{ let t=""; for(let i=Math.max(0,o-pre);i<Math.min(b.length,o+post);i++){const c=b[i]; t+= isP(c)?String.fromCharCode(c):(c===0?"\\0":"<"+c.toString(16).padStart(2,"0")+">");} return t; };
// ---------- A. K-1 II plaintext symbol table
{
  const b=fs.readFileSync("_research/k1II_ext/k1II_v251_fwdc240b.bin");
  const s=b.toString("latin1");
  const re=/([A-Za-z_][A-Za-z0-9_]{1,31})\s+,\s{1,3}0x([0-9a-f]{8})\r\n/g; let m; const rows=[];
  while((m=re.exec(s))!==null) rows.push({name:m[1],addr:parseInt(m[2],16),off:m.index});
  console.log("A. K-1 II plaintext symbol table: entries="+rows.length);
  const addrs=rows.map(r=>r.addr);
  let asc=true; for(let i=1;i<addrs.length;i++) if(addrs[i]<addrs[i-1]) asc=false;
  const uniq=new Set(addrs).size;
  const steps={}; for(let i=1;i<addrs.length;i++){const d=addrs[i]-addrs[i-1]; steps[d]=(steps[d]||0)+1;}
  console.log("   distinct addrs="+uniq+" monotonically ascending="+asc+" addr range=0x"+Math.min(...addrs).toString(16)+"..0x"+Math.max(...addrs).toString(16));
  console.log("   step histogram top6: "+Object.entries(steps).sort((a,c)=>c[1]-a[1]).slice(0,6).map(([d,n])=>"0x"+(+d).toString(16)+"x"+n).join(" "));
  const pages={}; for(const r of rows){ const pg=(r.addr>>>16)<<16; (pages[pg]=pages[pg]||[]).push(r); }
  console.log("   distinct 64KiB pages="+Object.keys(pages).length);
  for (const [pg,rs] of Object.entries(pages).sort((a,c)=>c[1].length-a[1].length).slice(0,12))
    console.log("     0x"+(+pg).toString(16).padStart(8,"0")+" n="+String(rs.length).padStart(3)+"  "+rs.slice(0,6).map(r=>r.name+"@0x"+r.addr.toString(16)).join(" "));
  // prefixes
  const pre2={}; for(const r of rows){ const p=(r.name.match(/^[A-Za-z]+[A-Za-z0-9]*?_/)||[r.name.slice(0,3)])[0]; pre2[p]=(pre2[p]||0)+1; }
  console.log("   name-prefix histogram: "+Object.entries(pre2).sort((a,c)=>c[1]-a[1]).slice(0,18).map(([p,n])=>p+"="+n).join(" "));
  fs.writeFileSync("_analysis/gen2_k1ii_symtab.json", JSON.stringify(rows,null,0));
  console.log("   first 12 rows: "+rows.slice(0,12).map(r=>r.name+" ,   0x"+r.addr.toString(16)).join(" | "));
  console.log("   page list (all): "+Object.keys(pages).map(p=>"0x"+(+p).toString(16)+":"+pages[p].length).join(" "));
}
// ---------- B. K-3 III linux/dt/partition contexts
{
  const b=fs.readFileSync("_research/k3III_ext/k3III_v220_fwdc233b.bin");
  const s=b.toString("latin1");
  console.log("\nB. K-3 III: Linux/DT/partition-ish literals (all occurrences, deduped by 12-byte window)");
  for (const kw of ["Linux","linux","kernel","/dev/","/proc/","/sys/","console","bootargs","rootfs","initramfs","busybox","dtb","DTB",".dts","compatible","partition","ext4","erofs","squashfs","ubifs","jffs2","mtd","mmcblk","init=","root="]) {
    const found=[]; const seen=new Set(); let i=0;
    while((i=s.indexOf(kw,i))>=0){ const w=ctx(b,i,26,26); const key=s.slice(Math.max(0,i-10),i+kw.length+10);
      if(!seen.has(key)){seen.add(key); found.push("0x"+i.toString(16)+" ["+w+"]");} i++; if(found.length>=7) break; }
    if(found.length) { console.log("  --- '"+kw+"' ("+found.length+" shown)"); for(const f of found) console.log("     "+f); }
  }
  // any kernel-cmdline shaped string: token=value pairs with '='
  console.log("  --- strings containing '=' and ending in common cmdline tokens");
  const re=/[A-Za-z0-9_\-\/\.]{2,32}=[A-Za-z0-9_\-\/\.:,]{1,40}(?=\s|\\0|$)/g; const cm=new Map(); let m;
  while((m=re.exec(s))!==null) cm.set(m[0],(cm.get(m[0])||0)+1);
  const cand=[...cm.entries()].filter(([k])=>/^(console|root|mem|init|earlyprintk|loglevel|mtdparts|bootargs|rootfstype|rootwait|quiet|rw|ip|nfsroot|clk_ignore|cpuidle|dma|video|cma|panic|kgdboc|androidboot)/.test(k));
  console.log("     kernel-cmdline-shaped candidates: "+(cand.length?cand.map(([k,n])=>k+"x"+n).join(" "):"(none)"));
}
