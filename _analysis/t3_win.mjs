
import fs from "node:fs";
const b = fs.readFileSync("_research/k3ii_decoded.bin");
const BASE = 0x02000000, WORDS = b.length>>2;
const rd = i => b.readUInt32LE(i*4);
const hx = n => "0x"+(n>>>0).toString(16).toUpperCase().padStart(8,"0");
const R = n => "r"+n;

function ror(v,r){ r&=31; return ((v>>>r)|(v<<(32-r)))>>>0; }
function condName(c){return ["eq","ne","cs","cc","mi","pl","vs","vc","hi","ls","ge","lt","gt","le","","nv"][c];}

// returns {text, rd_written:[regs], reads:[regs], mem:{rn,imm,width,write}, isLdrLit:{rd,addr}, kind}
function dec(w, addr){
  const o = {text:"", wr:[], mem:null, ldrlit:null, branch:false, isAl:true};
  const cond = (w>>>28)&15;
  const S = (w>>>20)&1;
  if (cond === 15) { o.text="(uncond/"+hx(w)+")"; o.wr=[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15]; o.isAl=false; return o; }
  const suf = cond===14?"":"{"+condName(cond)+"}";
  if (((w>>>25)&7)===5){ // B/BL
    let imm = w & 0xFFFFFF; if (imm & 0x800000) imm |= ~0xFFFFFF;
    const tgt = (addr + 8 + (imm<<2))>>>0;
    o.text = (w&0x01000000?"bl ":"b ")+hx(tgt); o.branch=true; return o;
  }
  if (((w>>>25)&7)===2 || ((w>>>25)&7)===3){ // single data transfer
    const P=(w>>>24)&1,U=(w>>>23)&1,B=(w>>>22)&1,W=(w>>>21)&1,L=(w>>>20)&1;
    const Rn=(w>>>16)&15, Rt=(w>>>12)&15, imm=w&0xFFF;
    if (Rn===15 && P===1 && ((w>>>25)&7)===2 && !B){ // ldr/str pc-rel with imm (U applied to imm)
      const tgt = (addr+8 + (U? imm : -imm))>>>0;
      const nm = P?(L?"ldr":"str"):(L?"ldrt":"strt");
      o.text = nm+" "+R(Rt)+", ["+hx(tgt)+"]"+(W?"!":"");
      if (L){ o.ldrlit = {rd:Rt, addr:tgt}; }
      else { o.mem = {rn:15, imm:0, width:4, write:true}; o.wr=[Rt]; }
      return o;
    }
    const nm = (L?"ldr":"str")+(B?"b":"");
    o.text = nm+" "+R(Rt)+", ["+R(Rn)+(imm?"+#"+hx(imm):"")+"]"+(P?"":"]")+(W?"!":"");
    if (!L){ o.mem={rn:Rn, imm, width:B?1:4, write:true}; }
    else { o.mem={rn:Rn, imm, width:B?1:4, write:false}; o.wr=[Rt]; }
    if (W) o.wr=[...o.wr, Rn];
    if (Rn===15 && L) o.ldrlit={rd:Rt, addr:(addr+8+(U?imm:-imm))>>>0};
    return o;
  }
  if (((w>>>25)&7)===4){ // LDM/STM
    const P=(w>>>24)&1,U=(w>>>23)&1,S=(w>>>22)&1,W=(w>>>21)&1,L=(w>>>20)&1;
    const Rn=(w>>>16)&15, list=w&0xFFFF; const regs=[]; for(let i=0;i<16;i++) if(list&(1<<i)) regs.push(i);
    o.text=(L?"ldm":"stm")+(U?"ib":"da")+" "+R(Rn)+"!{"+regs.map(R).join(",")+"}";
    o.mem={rn:Rn, imm:0, width:4, write:!L, block:true};
    if (L) o.wr=[...regs, ...(W?[Rn]:[])];
    return o;
  }
  if (((w>>>25)&7)===1){ // data proc imm / misc
    const op=(w>>>21)&15, Rd=(w>>>12)&15, Rn=(w>>>16)&15, imm=ror(w&0xFF,(w>>>8)&15);
    if (((w>>>24)&15)===0x8){ // movw/movt/movt etc.
      const imm4=(w>>>16)&15, imm12=w&0xFFF, v=((imm4<<12)|imm12)>>>0;
      const isT=(w>>>22)&1;
      o.text=(isT?"movt":"movw")+" "+R(Rd)+", #"+hx(v); o.wr=[Rd]; o.movw={rd:Rd,isT,val:v};
      return o;
    }
    const ops=["and","eor","sub","rsb","add","adc","sbc","rsc","tst","teq","cmp","cmn","orr","mov","bic","mvn"];
    const nm=ops[op]+(S && !(op>=8&&op<=11)?"s":"")+(cond===14?"":"{"+condName(cond)+"}");
    o.text=nm+" "+R(Rd)+", "+R(Rn)+", #"+hx(imm);
    if (op>=8&&op<=11) { o.text=ops[op]+(cond===14?"":"{"+condName(cond)+"}")+" "+R(Rn)+", #"+hx(imm); o.wr=[]; }
    else o.wr=[Rd];
    if (op===13||op===15||op===2||op===4) o.immop={rd:Rd, op,n:imm};
    return o;
  }
  if (((w>>>25)&7)===0){ // data proc reg / mul
    const op=(w>>>21)&15, Rd=(w>>>12)&15, Rn=(w>>>16)&15, Rm=w&15;
    if ((w&0x0FC000F0)===0x00000090){ o.text="mul "+R(Rd)+","+R(Rm)+","+R(Rn); o.wr=[Rd]; return o; }
    const ops=["and","eor","sub","rsb","add","adc","sbc","rsc","tst","teq","cmp","cmn","orr","mov","bic","mvn"];
    o.text=ops[op]+(cond===14?"":"{"+condName(cond)+"}")+" "+R(Rd)+","+R(Rn)+","+R(Rm);
    if (op>=8&&op<=11) o.wr=[]; else o.wr=[Rd];
    return o;
  }
  o.text = "("+hx(w)+")"; o.wr=[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15];
  return o;
}
function rdword(a){ const off=(a-BASE); if(off<0||off+4>b.length) return null; return b.readUInt32LE(off); }

function sim(startAddr, baseReg, maxN, label){
  const regs = new Array(16).fill(null);
  regs[baseReg] = {v:null, base:true};
  const hits=[];
  let clob = null;
  const log=[];
  const i0 = (startAddr-BASE)>>2;
  for (let k=i0; k<i0+maxN; k++){
    const a = BASE + k*4, w = rd(k), o = dec(w,a);
    log.push("  "+hx(a)+"  "+o.text);
    if (o.mem && o.mem.rn===baseReg){ hits.push({addr:a, imm:o.mem.imm, width:o.mem.width, write:o.mem.write, text:o.text}); }
    // update tracker
    if (o.ldrlit){ const v=rdword(o.ldrlit.addr); regs[o.ldrlit.rd]= {v: v===null?null:v>>>0}; }
    else if (o.movw){ regs[o.movw.rd] = {movw:o.movw.val, isT:o.movw.isT, part:true}; }
    else if (o.immop){
      const src = regs[o.immop.rd];
      if (src && src.v!==undefined && src.v!==null){ let nv=null; if(o.immop.op===4) nv=(src.v+o.immop.n)>>>0; else if(o.immop.op===2) nv=(src.v-o.immop.n)>>>0; regs[o.immop.rd]={v:nv}; }
      else if (src && src.part){ let nv=null; if(o.immop.op===4) nv=(src.movw + o.immop.n)>>>0; regs[o.immop.rd]={v:nv}; }
      else regs[o.immop.rd]={v:null};
    }
    else if (o.wr && o.wr.length){ for(const r of o.wr){ if(r===baseReg && !(o.mem&&o.mem.rn===baseReg&&o.mem.write)) { } regs[r]={v:null}; } }
  }
  return {log, hits};
}

const sites = [
  {name:"0xF8100000 r2 @0x02000280", addr:0x02000280, reg:2},
  {name:"0xF8100000 r0 @0x020B6358", addr:0x020B6358, reg:0},
  {name:"0xF8100000 r2 @0x022E6830", addr:0x022E6830, reg:2},
  {name:"0xF8102000 r1 @0x021283D0", addr:0x021283D0, reg:1},
  {name:"0xF8102000 r2 @0x022E6820", addr:0x022E6820, reg:2},
  {name:"0xF8100600 r1 @0x022E6938", addr:0x022E6938, reg:1},
  {name:"0xF810010C r14 @0x0200004C", addr:0x0200004C, reg:14},
  {name:"0xF8100110 r14 @0x02000070", addr:0x02000070, reg:14},
];
console.log("=== WINDOW: 12 instructions from ref (inclusive) ===");
for (const s of sites){
  const r = sim(s.addr, s.reg, 12, s.name);
  console.log("\n-- "+s.name);
  console.log(r.log.join("\n"));
  console.log("   ACCESS["+s.reg+"]: "+(r.hits.length? r.hits.map(h=>h.text).join(" | "):"none"));
}
