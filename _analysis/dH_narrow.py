
import sys
sys.path.insert(0,".")
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S

img=open("_analysis/p0_image.bin","rb").read()
CHECK=1_000_000
a=Cpu(img,mode="strict",with_devices=True,track_pages=True)
a.timer_enable=True
a.run(max_ins=CHECK)
sna=S.save(a)
print("base ins=%d pc=%08X" % (a.ins,a.mu.reg_read(UC_ARM_REG_PC)))

first=None
for k in range(1, 61):
    a.resume(CHECK+k)
    sa=S.save(a)
    b,_=S.restore(img,sna,mode="strict",with_devices=True)
    b.resume(CHECK+k)
    sb=S.save(b)
    pdiff=[x for x in set(sa.pages)&set(sb.pages) if sa.pages[x]!=sb.pages[x]]
    rdiff={n:(sa.regs[n],sb.regs.get(n)) for n in sa.regs if sa.regs[n]!=sb.regs.get(n)}
    extra=set(sb.pages)-set(sa.pages); miss=set(sa.pages)-set(sb.pages)
    ok = not pdiff and not rdiff and not extra and not miss
    if not ok:
        print("k=%-3d 分歧  PC a=%08X b=%08X  页差=%d(+%d/-%d)  寄存器=%s" % (
            k, a.mu.reg_read(UC_ARM_REG_PC), b.mu.reg_read(UC_ARM_REG_PC),
            len(pdiff), len(extra), len(miss),
            {n:(hex(x),hex(y)) for n,(x,y) in rdiff.items()}))
        if first is None: first=k
        if k>first+3: break
    if first is None and k%10==0:
        print("k=%d 一致" % k)
print("首个分歧 k =", first)
