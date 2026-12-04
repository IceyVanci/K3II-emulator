
// r4_sites.mjs — 全外设基址扫描 + 定时器模式筛选 + 指定基址明细
import fs from "node:fs";
const file = process.argv[2];
const listArg = process.argv[3] || "";
const BASE = 0x02000000;
const b = fs.readFileSync(file);
const N = b.length >> 2;
const rd = i => b.readUInt32LE(i * 4);
const hx = n => "0x" + (n >>> 0).toString(16).padStart(8, "0");
const inImg = a => a >= BASE && a < BASE + b.length;
const isPeriph = v => (v >= 0x30000000 && v < 0x40000000) || (v >= 0xFF000000 && v < 0xFFFF0000);
const OPS = {0:"AND",1:"EOR",2:"SUB",3:"RSB",4:"ADD",5:"ADC",6:"SBC",7:"RSC",8:"TST",9:"TEQ",10:"CMP",11:"CMN",12:"ORR",13:"MOV",14:"BIC",15:"MVN"};
function dpImm(ins){ if((ins&0x0C000000)!==0||((ins>>>25)&1)!==1) return null; const op=(ins>>>21)&15; if(op<8) return null;
  let imm=ins&0xFF; const rot=((ins>>>8)&0xF)*2; imm = rot?(((imm>>>rot)|(imm<<(32-rot)))>>>0):imm; return {op:OPS[op],imm}; }
function memOp(ins){ if(((ins>>>25)&7)!==2) return null; const P=(ins>>>24)&1,U=(ins>>>23)&1,B=(ins>>>22)&1,L=(ins>>>20)&1;
  if(!P) return null; return {L,B,Rn:(ins>>>16)&15,Rd:(ins>>>12)&15,off:U?(ins&0xFFF):-(ins&0xFFF)}; }

// 一遍扫描：收集所有外设基址的引用点
const refs = new Map();
function add(v,site,reg,kind){ if(!refs.has(v)) refs.set(v,[]); refs.get(v).push({site,reg,kind}); }
for (let i=0;i<N;i++){
  const ins = rd(i);
  if ((ins & 0x0F3F0000) === 0x051F0000) {               // LDR rX,[pc,#imm]
    const U=(ins>>>23)&1, imm=ins&0xFFF, d=(ins>>>12)&15;
    if (d!==15){ const t=(BASE+i*4+8+(U?imm:-imm))>>>0;
      if((t&3)===0 && inImg(t)){ const v=rd((t-BASE)>>2); if(isPeriph(v)) add(v, i, d, "L"); } }
  }
  if ((ins & 0x0FF00000) === 0x03000000) {               // MOVW
    const d=(ins>>>12)&15, lo=(((ins>>>16)&0xF)<<12)|(ins&0xFFF);
    for(let k=i+1;k<=i+6&&k<N;k++){ const w=rd(k);
      if((w&0x0FF00000)!==0x03400000||((w>>>12)&15)!==d) continue;
      const hi=(((w>>>16)&0xF)<<12)|(w&0xFFF); const v=((hi<<16)|lo)>>>0;
      if(isPeriph(v)) add(v,i,d,"M"); break; }
  }
}
function analyse(v){
  const arr = refs.get(v)||[]; const agg=new Map(); const imm=new Map();
  for(const r of arr) for(let k=r.site+1;k<Math.min(r.site+61,N);k++){
    const ins=rd(k); const m=memOp(ins);
    if(m && m.Rn===r.reg && m.off>=0){ const key=(m.L?"R":"W")+(m.B?"8":"32")+":"+hx(m.off); agg.set(key,(agg.get(key)||0)+1); }
    const dp=dpImm(ins); if(dp&&(dp.op==="MOV"||dp.op==="ORR"||dp.op==="BIC")&&dp.imm!==0) imm.set(hx(dp.imm),(imm.get(hx(dp.imm))||0)+1);
  }
  return {arr,agg,imm};
}
// --- 报告 A：定时器模式（同基址上出现 +0x00 且有 +0x04 与 +0x08 访问）---
console.log("== 报告A：疑似定时器模式（+0x00 与 +0x04 与 +0x08 同基址出现）==");
const pat=[];
for(const v of refs.keys()){ const {arr,agg}=analyse(v);
  const has=k=>agg.has("R32:"+k)||agg.has("W32:"+k)||agg.has("R8:"+k)||agg.has("W8:"+k);
  if(has("0x00000000") && has("0x00000004") && has("0x00000008")) pat.push({v,n:arr.length,agg}); }
pat.sort((a,c)=>c.n-a.n);
for(const p of pat.slice(0,25)){
  const s=[...p.agg.entries()].sort((a,c)=>c[1]-a[1]).filter(([k])=>Number(k.split(":")[1])<=0x40).map(([k,c])=>k+"x"+c).join(" ");
  console.log("  "+hx(p.v)+"  refs="+String(p.n).padStart(3)+"  "+s);
}
console.log("  (符合该模式的基址数="+pat.length+" / 外设基址总数="+refs.size+")");

// --- 报告 B：指定基址明细 ---
for(const s0 of listArg.split(",").filter(Boolean)){
  const t=parseInt(s0,16)>>>0; const {arr,agg,imm}=analyse(t);
  console.log("\n== 基址 "+hx(t)+" ：引用点 "+arr.length+" ==");
  if(!arr.length){ console.log("  (无 pc-rel 字面量 / MOVW-MOVT 引用)"); continue; }
  console.log("  引用形式: L(pc-rel LDR)="+arr.filter(r=>r.kind==="L").length+"  M(movw/movt)="+arr.filter(r=>r.kind==="M").length);
  console.log("  -- 偏移汇总 (R=读 W=写 / 32=字 8=字节) --");
  for(const [k,c] of [...agg.entries()].sort((a,c)=>c[1]-a[1])) console.log("     "+k.padEnd(16)+" x"+c);
  console.log("  -- 60 条窗口内 MOV/ORR/BIC 立即数 TOP20 --");
  for(const [k,c] of [...imm.entries()].sort((a,c)=>c[1]-a[1]).slice(0,20)) console.log("     "+k+" x"+c);
  console.log("  -- 前 10 个引用点 --");
  for(const r of arr.slice(0,10)) console.log("     "+hx(BASE+r.site*4)+" r"+r.reg+" "+r.kind);
}
