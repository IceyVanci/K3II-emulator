
import sys
sys.path.insert(0,".")
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S

img=open("_analysis/p0_image.bin","rb").read()
CHECK=1_000_000

def mk():
    c=Cpu(img,mode="strict",with_devices=True,track_pages=True)
    c.timer_enable=True
    c.run(max_ins=CHECK)
    return c

c=mk()
snap=S.save(c)
print("snapshot at ins=%d pc=%08X stop=%s" % (c.ins, c.mu.reg_read(UC_ARM_REG_PC), c._stop_reason))

for k in (1,2,3,5,10,20,50):
    a=mk(); a.resume(CHECK+k)
    b,_=S.restore(img,snap,mode="strict",with_devices=True); b.resume(CHECK+k)
    sa=S.save(a); sb=S.save(b)
    diff = (set(sa.pages)!=set(sb.pages)) or sa.regs!=sb.regs or sa.counters!=sb.counters \
           or dict(sa.devices)!=dict(sb.devices)
    pagediff=[x for x in set(sa.pages)&set(sb.pages) if sa.pages[x]!=sb.pages[x]]
    regdiff=[n for n in sa.regs if sa.regs[n]!=sb.regs.get(n)]
    print("k=%-3d ins a=%d b=%d  PC a=%08X b=%08X  页差=%d 寄存器差=%s 总%s" % (
        k, a.ins, b.ins, a.mu.reg_read(UC_ARM_REG_PC), b.mu.reg_read(UC_ARM_REG_PC),
        len(pagediff), regdiff[:6], "不一致" if diff or pagediff else "一致"))
    if pagediff[:3]: print("     页:", [hex(x) for x in pagediff[:3]])
