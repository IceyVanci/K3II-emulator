
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
def callers(tgt):
    out=[]
    for o in range(0,N-3,4):
        w=struct.unpack_from("<I",IMG,o)[0]
        if (w>>28)==0xF: continue
        k=(w>>25)&7
        if k in (0b100,0b101):
            t=BASE+o+8+(sext(w&0xFFFFFF,24)<<2)
            if t==tgt: out.append(BASE+o)
    return out
for t,name in [(0x024F4D14,"层上传器")]:
    c=callers(t)
    print("0x%08X (%s) 的调用者: %d 个  %s"%(t,name,len(c),", ".join("0x%08X"%x for x in c[:10])))
print("")
# 也找函数指针表里引用它的地方
nd=struct.pack("<I",0x024F4D14)
i=0; lit=[]
while True:
    j=IMG.find(nd,i)
    if j<0: break
    lit.append(BASE+j); i=j+1
print("字面量 0x024F4D14 出现 %d 处: %s"%(len(lit),", ".join("0x%08X"%x for x in lit[:10])))
