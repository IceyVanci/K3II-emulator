
import json, struct, collections, bisect, array
from capstone import *
from capstone.arm import *

IMG=open('_analysis/p0_image.bin','rb').read(); BASE=0x02000000; END=BASE+len(IMG)
arr=array.array('I'); arr.frombytes(IMG[:len(IMG)//4*4]); n=len(arr)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); md.detail=True

# ---- 1. code extent by zero density per 64KB
print("== zero density per 1MB block ==")
blk=0x100000
for b in range(0, len(IMG)//blk+1):
    chunk=IMG[b*blk:(b+1)*blk]
    if not chunk: break
    z=chunk.count(0)
    print("  %08X..%08X zero%%=%5.1f"%(BASE+b*blk, BASE+(b+1)*blk, 100.0*z/len(chunk)))

# ---- 2. terminator word scan
def is_term_word(w):
    if w==0xE12FFF1E: return True          # bx lr
    if (w & 0xFFFF8000)==0xE8BD8000: return True   # pop {...,pc}
    if w==0xE1A0F00E: return True          # mov pc,lr
    if (w & 0x0FD08000)==0x08908000: return True   # ldmXX rX!,{...,pc}
    if (w & 0x0FFFFFFF)==0x0FFFFFFE: pass
    return False
push_lr=[]; b_sites=[]
term_after=set()
for i in range(n):
    w=arr[i]
    if (w & 0xFFFF4000)==0xE92D4000: push_lr.append(BASE+i*4)
    if (w>>24)==0xEB:
        imm=w&0xFFFFFF
        if imm&0x800000: imm-=0x1000000
        b_sites.append((BASE+i*4, BASE+i*4+8+(imm<<2)))
    if is_term_word(w): term_after.add(BASE+i*4+4)
print("push_lr",len(push_lr),"blwords",len(b_sites),"term_after",len(term_after))
json.dump({"push_lr":[hex(x) for x in push_lr]}, open('_analysis/re_f3_tmp.json','w'))
