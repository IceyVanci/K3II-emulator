
import fs from "node:fs";
const b=fs.readFileSync("_research/k3ii_decoded.bin");
const BASE=0x02000000,WORDS=b.length>>2;
const hx=n=>"0x"+(n>>>0).toString(16).toUpperCase().padStart(8,"0");
const R=n=>"r"+n;
function ror(v,r){r&=31;return ((v>>>r)|(v<<(32-r)))>>>0;}
function condN(c){return ["eq","ne","cs","cc","mi","pl","vs","vc","hi","ls","ge","lt","gt","le","","nv"][c];}
function dec(w,addr){
  const o={text:"",wr:[],mem:null,ldrlit:null,immop:null,movw:null,br:false};
  const cond=(w>>>28)&15;
  if(cond===15){o.text="(C15 "+hx(w)+")";o.wr=[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15];return o;}
  const s=cond===14?"":"{"+condN(cond)+"}";
  const b2725=(w>>>25)&7;
  if(b2725===5){let im=w&0xFFFFFF;if(im&0x800000)im|=~0xFFFFFF;o.text=(w&0x01000000?"bl ":"b ")+hx((addr+8+(im<<2))>>>0);o.br=true;return o;}
  if(b2725===2||b2725===3){
    const P=(w>>>24)&1,U=(w>>>23)&1,B=(w>>>22)&1,W=(w>>>21)&1,L=(w>>>20)&1,Rn=(w>>>16)&15,Rt=(w>>>12)&15,imm=w&0xFFF;
    const nm=(L?"ldr":"str")+(B?"b":"");
    if(Rn===15){const t=(addr+8+(U?imm:-imm))>>>0;o.text=nm+" "+R(Rt)+", ["+hx(t)+"]"+(W?"!":"");if(L){o.ldrlit={rd:Rt,addr:t};}else{o.wr=[Rt];}return o;}
    o.text=nm+" "+R(Rt)+", ["+R(Rn)+(imm?"+#"+hx(imm):"")+"]"+(W?"!":"");
    o.mem={rn:Rn,imm,width:B?1:4,write:!L};
    if(!L)o.wr=[Rt];else o.wr=[Rt];
    if(W)o.wr.push(Rn);
    return o;
  }
  if(b2725===4){
    const L=(w>>>20)&1,W=(w>>>21)&1,Rn=(w>>>16)&15,list=w&0xFFFF,regs=[];
    for(let i=0;i<16;i++)if(list&(1<<i))regs.push(i);
    o.text=(L?"ldm":"stm")+" "+R(Rn)+(W?"!":"")+"{"+regs.map(R).join(",")+"}";
    o.mem={rn:Rn,imm:0,width:4,write:!L,block:true};
    if(L)o.wr=[...regs,...(W?[Rn]:[])];
    return o;
  }
  if(b2725===1){
    const op=(w>>>21)&15,Rd=(w>>>12)&15,Rn=(w>>>16)&15,imm=ror(w&0xFF,(w>>>8)&15);
    if((w&0x0FBF0000)===0x03000000||(w&0x0FBF0000)===0x03400000){
      const isT=(w>>>22)&1,v=((((w>>>16)&15)<<12)|(w&0xFFF))>>>0;
      o.text=(isT?"movt":"movw")+" "+R(Rd)+", #"+hx(v);o.wr=[Rd];o.movw={rd:Rd,val:v,isT};return o;
    }
    const ops=["and","eor","sub","rsb","add","adc","sbc","rsc","tst","teq","cmp","cmn","orr","mov","bic","mvn"];
    if(op>=8&&op<=11){o.text=ops[op]+s+" "+R(Rn)+", #"+hx(imm);o.wr=[];return o;}
    o.text=ops[op]+s+" "+R(Rd)+", "+R(Rn)+", #"+hx(imm);o.wr=[Rd];o.immop={rd:Rd,op,n:imm};return o;
  }
  if(b2725===0){
    const op=(w>>>21)&15,Rd=(w>>>12)&15,Rn=(w>>>16)&15,Rm=w&15;
    if((w&0x0FC000F0)===0x00000090){o.text="mul "+R(Rd)+","+R(Rm)+","+R(Rn);o.wr=[Rd];return o;}
    const ops=["and","eor","sub","rsb","add","adc","sbc","rsc","tst","teq","cmp","cmn","orr","mov","bic","mvn"];
    if(op>=8&&op<=11){o.text=ops[op]+s+" "+R(Rn)+","+R(Rm);o.wr=[];return o;}
    o.text=ops[op]+s+" "+R(Rd)+","+R(Rn)+","+R(Rm);o.wr=[Rd];return o;
  }
  o.text="(raw "+hx(w)+")";o.wr=[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15];return o;
}
function dw(a){const o=a-BASE;return (o<0||o+4>b.length)?null:b.readUInt32LE(o);}
function trace(addr,reg,n,showclob){
  const regs=new Array(16).fill(undefined); regs[reg]={v:null,tag:"BASE"};
  const i0=(addr-BASE)>>2; const out=[]; const hits=[]; let clob=null;
  for(let k=i0;k<i0+n;k++){
    const a=BASE+k*4,w=b.readUInt32LE(k*4),o=dec(w,a);
    let note="";
    if(o.mem&&o.mem.rn===reg&&!clob){hits.push(a+" "+o.text);note="   <== ["+R(reg)+"]";}
    out.push(hx(a)+"  "+o.text+note);
    if(o.ldrlit){const v=dw(o.ldrlit.addr);regs[o.ldrlit.rd]={v:v===null?null:v>>>0,tag:"lit@"+hx(o.ldrlit.addr)};if(o.ldrlit.rd===reg&&!clob&&v!==null&&(v>>>0)!== (regs[reg]&&regs[reg].v))clob="reload@"+hx(a)+" <- "+hx(v);}
    else if(o.movw){regs[o.movw.rd]={v:o.movw.val,part:true};}
    else if(o.immop){const s0=regs[o.immop.rd];let v=null;const base=s0&&(s0.v!==undefined?s0.v:(s0.part?s0.movw:null));
      if(base!==null&&base!==undefined){if(o.immop.op===4)v=(base+o.immop.n)>>>0;else if(o.immop.op===2)v=(base-o.immop.n)>>>0;}
      regs[o.immop.rd]={v}; if(o.immop.rd===reg&&v===null&&!clob)clob="clobber@"+hx(a);}
    else if(o.wr&&o.wr.length&&o.wr.includes(reg)&&!(o.mem&&o.mem.rn===reg&&o.mem.write&&false)){regs[reg]={v:null};if(!clob&&!(o.mem&&o.mem.rn===reg))clob="clobber@"+hx(a);}
    // note: a STR to [reg] does not clobber reg
    if(o.mem&&o.mem.rn===reg&&o.mem.write){regs[reg]=regs[reg];}
  }
  return {out,hits,clob};
}
const jobs=[
 [0x02000280,2,60,"0xF8100000 site A (reset-path)"],
 [0x021283D0,1,60,"0xF8102000 site A"],
 [0x020B6358,0,30,"0xF8100000 site B-1"],
 [0x020B6398,0,30,"0xF8100000 site B-2"],
 [0x022E6830,2,20,"0xF8100000 site C"],
 [0x022E6820,2,20,"0xF8102000 site B"],
 [0x022E6938,1,60,"0xF8100600 site A"],
 [0x022E6C20,1,24,"0xF8100600 site B (poll)"],
 [0x022E6C68,1,24,"0xF8100600 site C"],
 [0x022E707C,1,24,"0xF8100600 site D"],
 [0x020D8A88,2,20,"0xF810000C"],
 [0x020D8B20,2,20,"0xF8100010"],
 [0x02305724,7,20,"0xF8100200"],
];
for(const [a,r,n,lbl] of jobs){
  const t=trace(a,r,n);
  console.log("\n===== "+lbl+"  @ "+hx(a)+" r"+r+"   clob="+(t.clob||"-"));
  console.log(t.out.join("\n"));
  console.log("  HITS: "+t.hits.join(" | "));
}
