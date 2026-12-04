
import sys, struct
sys.path.insert(0,".")
from capstone import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
def lit(ins_addr):
    o=ins_addr-BASE
    w=int.from_bytes(IMG[o:o+4],"little")
    md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
    i=list(md.disasm(IMG[o:o+4], ins_addr))[0]
    # ldr rX,[pc,#imm]
    import re
    m=re.search(r"\[pc, #(-?0x[0-9a-f]+|-?\d+)\]", i.op_str)
    if not m: return None, i.op_str
    imm=int(m.group(1),0)
    tgt=ins_addr+8+imm
    return tgt, i.mnemonic+" "+i.op_str
for a in (0x02120C04, 0x02120B8C, 0x02120B60):
    t,op=lit(a)
    val=int.from_bytes(IMG[t-BASE:t-BASE+4],"little") if t else 0
    print("0x%08X: %-24s -> 字面量@0x%08X = 0x%08X" % (a,op,t or 0,val))
print()
c,_=S.restore(IMG, S.read("_checkpoints/woken.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a): return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
for a in (0x02120C04, 0x02120B8C):
    t,_=lit(a)
    g=int.from_bytes(IMG[t-BASE:t-BASE+4],"little")
    print("全局 0x%08X 当前值 = 0x%08X" % (g, u32(g)))
print()
print("另一处 0x02120B60 的全局:", hex(int.from_bytes(IMG[(0x02120B60+8+0x134)-BASE:(0x02120B60+8+0x134)-BASE+4],"little")))
