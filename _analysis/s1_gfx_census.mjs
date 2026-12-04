#!/usr/bin/env node
// S1 - GFX100S reference-project census (reproducible)
// usage: node _analysis/s1_gfx_census.mjs <path-to-gfx100s-emulator-main>
// line counting: count '\n'; add 1 if file lacks trailing newline (NOT wc -l semantics)
import fs from 'node:fs';
import path from 'node:path';

const root = process.argv[2] ?? 'F:/gfx100s-emulator/gfx100s-emulator-main';
const L = (s) => console.log(s);

function countLines(f){ const t=fs.readFileSync(f,'utf8'); const n=(t.match(/\n/g)||[]).length; return n + (t.endsWith('\n')?0:1); }
function walk(dir, exts, cb){ let es; try{ es=fs.readdirSync(dir,{withFileTypes:true}); }catch{ return; }
  for(const e of es){ const p=path.join(dir,e.name);
    if(e.isDirectory()){ if(/^(build|\.gradle|node_modules|\.git)$/.test(e.name)) continue; walk(p,exts,cb); }
    else if(exts.has(path.extname(e.name))) cb(p); } }
function moduleLines(dir, exts){ let main=0,test=0,files=0,src='';
  walk(dir,exts,(p)=>{ const n=countLines(p); files++;
    if(p.includes(path.sep+'src'+path.sep+'test')) test+=n; else main+=n; });
  if(exts.has('.kt')) walk(path.join(dir,'src','main'),exts,(p)=>{ src+=fs.readFileSync(p,'utf8'); });
  return {main,test,total:main+test,files,src}; }
const med=(a)=>{ const s=[...a].sort((x,y)=>x-y); const n=s.length; return n?(n%2?s[(n-1)/2]:(s[n/2-1]+s[n/2])/2):0; };
const sum=(a,k)=>a.reduce((x,y)=>x+(y[k]||0),0);

const devDir = path.join(root,'catalog','devices');
const devFiles = fs.readdirSync(devDir).filter((f)=>f.endsWith('.yaml')).sort();
const rows=[];
for(const f of devFiles){
  const j = JSON.parse(fs.readFileSync(path.join(devDir,f),'utf8')); // extension .yaml, payload is JSON
  let regs=0,fields=0,words=0;
  for(const p of (j.ports||[])) for(const r of (p.registers||[])){ regs++; fields+=(r.fields||[]).length; words+=(r.count||1); }
  const m = moduleLines(path.join(root,'components',j.componentId), new Set(['.kt','.java']));
  rows.push({c:j.componentId,status:j.implementationStatus,ports:(j.ports||[]).length,regs,fields,words,
    main:m.main,test:m.test,total:m.total,files:m.files,
    tick:/TickAwareMmioDevice/.test(m.src), irq:/InterruptSource|InterruptSink|setLine\(|assertLine|InterruptRoute/.test(m.src),
    dma:/DmaPort|DmaMemory|dmaRequest/.test(m.src)});
}

L('== SECTION 1: catalog/devices/*.yaml ==');
L('files='+devFiles.length+' ports='+sum(rows,'ports')+' registerEntries='+sum(rows,'regs')+' fieldEntries='+sum(rows,'fields')+' expandedWords='+sum(rows,'words'));
L('components: main='+sum(rows,'main')+' test='+sum(rows,'test')+' total='+sum(rows,'total')+' ktFiles='+sum(rows,'files')+' testShare='+(sum(rows,'test')/sum(rows,'total')*100).toFixed(1)+'%');
L('');
L('component,status,ports,regEntries,fields,expandedWords,main,test,total,linesPerRegEntry');
for(const r of rows) L([r.c,r.status,r.ports,r.regs,r.fields,r.words,r.main,r.test,r.total, r.regs?(r.main/r.regs).toFixed(1):'-'].join(','));

L(''); L('== SECTION 2: tiers ==');
const mm = rows.filter((r)=>r.regs>0);
const simple = mm.filter((r)=>!r.tick&&!r.irq&&!r.dma);
const stateful = mm.filter((r)=>r.tick||r.irq||r.dma);
const stats=(name,list)=>{ const lr=list.filter((x)=>x.regs>0).map((x)=>x.main/x.regs);
  L(name+' n='+list.length+' medianRegEntries='+med(list.map((x)=>x.regs))+' medianMain='+med(list.map((x)=>x.main))
    +' meanMain='+(sum(list,'main')/list.length).toFixed(0)+' medianLinesPerRegEntry='+(lr.length?med(lr).toFixed(1):'-'));
  L('   '+list.map((x)=>x.c+'('+x.regs+'r/'+x.main+'L)').join(' ')); };
stats('ALL_MMIO',mm); stats('A_SIMPLE(no tick/irq/dma)',simple); stats('B_STATEFUL(any tick/irq/dma)',stateful);
stats('regs<40',mm.filter((r)=>r.regs<40)); stats('regs>=40',mm.filter((r)=>r.regs>=40));
L('globalLinesPerRegEntry(MMIO)='+(sum(mm,'main')/sum(mm,'regs')).toFixed(2));
L('nonMMIO_components='+(rows.length-mm.length)+' main='+sum(rows.filter((r)=>r.regs===0),'main'));

L(''); L('== SECTION 3: 5 boot modules ==');
for(const c of ['soc-gic','soc-timer','soc-uart','soc-dram','soc-gpio']){
  const r=rows.find((x)=>x.c===c);
  L(c+' regEntries='+r.regs+' words='+r.words+' main='+r.main+' test='+r.test+' total='+r.total+' linesPerEntry='+(r.main/r.regs).toFixed(1)+' linesPerWord='+(r.main/r.words).toFixed(1)); }
const five=rows.filter((r)=>['soc-gic','soc-timer','soc-uart','soc-dram','soc-gpio'].includes(r.c));
L('SUM5 main='+sum(five,'main')+' test='+sum(five,'test')+' total='+sum(five,'total')+' regEntries='+sum(five,'regs')+' words='+sum(five,'words'));

L(''); L('== SECTION 4: top-level modules ==');
const extsAll=new Set(['.kt','.java','.c','.cc','.cpp','.h','.hpp','.kts']);
const extsSrc=new Set(['.kt','.java']);
for(const t of ['runtime','desktop','cpu-dynarmic','firmware','address-catalog','component-api','lenses','tools','components']){
  let tot=0,byExt={}; walk(path.join(root,t),extsAll,(p)=>{ const n=countLines(p); tot+=n; const e=path.extname(p); byExt[e]=(byExt[e]||0)+n; });
  let srcOnly=0; walk(path.join(root,t),extsSrc,(p)=>{ srcOnly+=countLines(p); });
  L(String(t).padEnd(16)+' all='+String(tot).padStart(7)+' kt+java='+String(srcOnly).padStart(7)+'  '+JSON.stringify(byExt)); }

L(''); L('== SECTION 5: top 12 components by total lines ==');
for(const r of [...rows].sort((a,b)=>b.total-a.total).slice(0,12))
  L(r.c.padEnd(16)+' total='+String(r.total).padStart(6)+' main='+String(r.main).padStart(6)+' test='+String(r.test).padStart(6)+' regs='+r.regs);
L(''); L('SOC_FAMILY main='+sum(rows.filter((r)=>r.c.startsWith('soc-')),'main')+' total='+sum(rows.filter((r)=>r.c.startsWith('soc-')),'total'));
L('DEVICE_FAMILY main='+sum(rows.filter((r)=>!r.c.startsWith('soc-')),'main')+' total='+sum(rows.filter((r)=>!r.c.startsWith('soc-')),'total'));
