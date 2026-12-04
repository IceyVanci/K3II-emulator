
import json, collections, bisect, array, sys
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
G=json.load(open('_analysis/re_f9_getters.json',encoding='utf-8'))
getters={int(k,16):v for k,v in G.items()}
rev={}
for ge,v in getters.items():
    for c in v["callers"]: rev.setdefault(c,[]).append(ge)
def dump(func, maxn=400):
    print("=== FUNC %08X (getter calls: %d)"%(func,len(rev.get(func,[]))))
    a=func; cnt=0
    while cnt<maxn:
        g=None
        for ins in md.disasm(IMG[a-BASE:a-BASE+4],a,1): g=ins
        if g is None: print("   <decode fail>"); break
        tag=""
        if g.mnemonic in ('bl','blx'):
            tgt=None
            for op in g.operands:
                if op.type==ARM_OP_IMM: tgt=op.imm
            if tgt in getters:
                v=getters[tgt]
                tag="   ; -> %s %s  [%s]"%(",".join("%08X"%x for x in v["addrs"][:3]), v["rw"], ";".join(v["field"][:3]))
            elif tgt: tag="   ; -> %08X"%tgt
        print("  %08X  %-8s %-32s%s"%(g.address,g.mnemonic,g.op_str,tag))
        cnt+=1
        if is_term(w32(a)): break
        a+=4
for f in sys.argv[1:]:
    dump(int(f,16))
