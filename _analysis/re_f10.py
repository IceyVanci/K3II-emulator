
import json, collections, bisect, array
from capstone import *
from capstone.arm import *
IMG=open('_analysis/p0_image.bin','rb').read(); BASE=0x02000000; LEN=len(IMG)
arr=array.array('I'); arr.frombytes(IMG[:LEN//4*4]); n=len(arr)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True
def w32(va):
    o=va-BASE
    return int.from_bytes(IMG[o:o+4],'little') if 0<=o<=LEN-4 else None
def is_term(w):
    if w is None: return False
    return w==0xE12FFF1E or (w&0xFFFF8000)==0xE8BD8000 or w==0xE1A0F00E or (w&0x0FD08000)==0x08908000
cands=set(); bl=collections.defaultdict(list)
for i in range(n):
    w=arr[i]; a=BASE+i*4
    if (w & 0xFFFF4000)==0xE92D4000: cands.add(a)
    if is_term(w): cands.add(a+4)
    if (w>>24)==0xEB:
        imm=w&0xFFFFFF
        if imm&0x800000: imm-=0x1000000
        t=a+8+(imm<<2)
        if BASE<=t<BASE+LEN: bl[t].append(a)
cands=sorted(cands)
def find_entry(pc,maxwin=0x2000):
    i=bisect.bisect_right(cands,pc)-1
    if i<0: return None
    e=cands[i]
    return e if pc-e<=maxwin else None

# ---- 1. 找 "==N 谓词" 函数: and r0,r0,#mask ; cmp r0,#N ; moveq r0,#1 ; movne r0,#0
PRED={}
for i in range(n-3):
    if arr[i]==0xE2000003 and arr[i+1]==0xE3500003 and arr[i+2]==0x03A00001 and arr[i+3]==0x13A00000:
        a=BASE+i*4
        e=find_entry(a)
        PRED[e if e else a]={"kind":"state==3","at":a}
    # ubfx + cmp
for i in range(n-2):
    w=arr[i]
    # ldr r0,[r0] ; ldr r0,[r0] ; and r0,r0,#mask ; cmp r0,#N ; moveq/movne
    if (w & 0x0FFF0FFF)==0xE5900000 and arr[i+1]==0xE3500000 and True:
        pass
print("state==3 predicate functions:", len(PRED))
for e,v in sorted(PRED.items()): print("   %08X  (%s)"%(e,v["kind"]))

# ---- 2. 找这些谓词的调用点，及所在的循环
def func_body(entry):
    out=[];a=entry
    while True:
        g=None
        for ins in md.disasm(IMG[a-BASE:a-BASE+4],a,1): g=ins
        if g is None: break
        out.append(g)
        if is_term(w32(a)): break
        a+=4
        if len(out)>2500: break
    return out
WAIT=[]
for pe in PRED:
    for s in bl.get(pe,[]):
        cr=find_entry(s)
        if not cr or cr==pe: continue
        body=func_body(cr)
        if not body: continue
        addrs=[x.address for x in body]
        idx=addrs.index(s) if s in addrs else None
        if idx is None: continue
        # 找 cmp r0,#0 ; bne/cmp 之后的条件回跳
        lo=None
        for j in range(idx+1,min(idx+8,len(body))):
            ins=body[j]
            if ins.mnemonic in ('cmp','movs') and 'r0' in ins.op_str.split(',')[0]:
                for k in range(j+1,min(j+4,len(body))):
                    b2=body[k]
                    if b2.mnemonic in ('b','bne','beq','bgt','blt','bge','ble','bhi','bls','bcs','bcc','bmi','bpl'):
                        tgt=None
                        for op in b2.operands:
                            if op.type==ARM_OP_IMM: tgt=op.imm
                        if tgt is not None and tgt<=s: lo=(b2.address,b2.mnemonic,tgt)
                        break
                break
        # 是否有 delay 调用
        delay=any(x.mnemonic=='bl' and x.operands and x.operands[0].type==ARM_OP_IMM and x.operands[0].imm in (0x0270BF34,0x0270BF3C) for x in body)
        WAIT.append({"pred":pe,"caller":cr,"site":s,"loop":lo,"delay":delay})
print()
print("== 等待循环（谓词+延时+回跳） ==")
seen=set()
for w in sorted(WAIT,key=lambda w:(w["caller"],w["site"])):
    if w["loop"] is None: continue
    key=(w["caller"],w["site"])
    if key in seen: continue
    seen.add(key)
    print("  caller %08X  call@%08X  loop %08X %s -> %08X delay=%s"%(
        w["caller"],w["site"],w["loop"][0],w["loop"][1],w["loop"][2],w["delay"]))
print("total wait loops:",len(seen))
json.dump([{k:(hex(v) if isinstance(v,int) else v) for k,v in w.items()} for w in WAIT],
          open('_analysis/re_f10_wait.json','w'), indent=1)
