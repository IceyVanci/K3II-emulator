
"""A9 启动时有没有释放 C-Core？以及 IRQ 0xB0/0xBB/0xBA 的处理者是谁。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
def u32(a):
    if not (0x02000000 <= a < 0x02000000+len(IMG)): return None
    return int.from_bytes(IMG[a-0x02000000:a-0x02000000+4],"little")

c=Cpu(IMG, mode="strict", with_devices=True)
uc=c.mu
HITS=[]
def onw(uc_,access,address,size,value,user):
    if 0xC0001FF0 <= address < 0xC0002000:
        HITS.append((c.ins, uc_.reg_read(UC_ARM_REG_PC), address, size, value&0xFFFFFFFF))
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True
st=c.run(max_ins=3_600_000)
print("严格基线 stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
print("对 0xC0001FF0-0xC0001FFF 的写: %d 次"%len(HITS))
for ins,pc,a,s,v in HITS[:12]:
    print("   ins=%-10d pc=0x%08X -> 0x%08X (size %d) = 0x%08X"%(ins,pc,a,s,v))
print("")
print("=== IRQ 表里 0xB0/0xBB/0xBA 的项 ===")
tbl=u32(0x40308118) or 0
print("  表基址 = 0x%08X"%(tbl or 0))
if tbl:
    for irq in (0xAF,0xB0,0xB1,0xB9,0xBA,0xBB,0xBC):
        e=tbl+irq*0x40
        print("  IRQ 0x%02X (entry 0x%08X): +0x00=0x%08X +0x04=0x%08X +0x08=0x%08X"%(
            irq,e,u32(e) or 0,u32(e+4) or 0,u32(e+8) or 0))
