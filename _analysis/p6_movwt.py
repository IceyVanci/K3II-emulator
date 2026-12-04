
import struct,sys
sys.path.insert(0,r"_analysis")
from p6_lib import *
def movw_val(w):
    if (w & 0x0FF00000)!=0x03000000: return None
    imm16=((w>>16)&0xF)<<12 | (w&0xFFF)
    return ((w>>12)&0xF, imm16)
def movt_val(w):
    if (w & 0x0FF00000)!=0x03400000: return None
    imm16=((w>>16)&0xF)<<12 | (w&0xFFF)
    return ((w>>12)&0xF, imm16)
seq=[]
for a in range(BASE, END-4, 4):
    w=u32(a)
    m=movw_val(w)
    if m: seq.append(("movw",a,m[0],m[1])); continue
    m=movt_val(w)
    if m: seq.append(("movt",a,m[0],m[1]))
print("movw/movt count:",len(seq))
# pair: movw then movt within 8 instruction slots, same rd
consts={}
i=0
while i < len(seq):
    k,a,rd,imm=seq[i]
    if k=="movw":
        for j in range(i+1, min(i+9,len(seq))):
            k2,a2,rd2,imm2=seq[j]
            if rd2==rd and k2=="movt":
                consts[a]=( (imm2<<16)|imm )&0xFFFFFFFF
                break
    i+=1
print("paired consts:",len(consts))
# does any const == 0x24C6174 area?
for a,v in consts.items():
    if 0x24C6100<=v<0x24C6420:
        print("MATCH %08X -> %08X"%(a,v))
# histogram of high bytes
from collections import Counter
c=Counter((v>>24) for v in consts.values())
print("high-byte histogram:", sorted(c.items(), key=lambda x:-x[1])[:20])
print()
print("consts with top byte 0x03:", ["%08X@%08X"%(v,a) for a,v in consts.items() if (v>>24)==0x03][:60])
print()
print("consts with top nibble 0xD:", ["%08X@%08X"%(v,a) for a,v in consts.items() if (v>>28)==0xD][:80])
