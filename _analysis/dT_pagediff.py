
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
CHECK=8_000_000; EXTRA=2_000_000
a=Cpu(img,mode="strict",with_devices=True,track_pages=True); a.timer_enable=True
a.run(max_ins=CHECK); sna=S.save(a)
b,_=S.restore(img,sna,mode="strict",with_devices=True)
a.resume(CHECK+EXTRA); b.resume(CHECK+EXTRA)
A=S.save(a); B=S.save(b)
page=0x40A17000
da=A.pages.get(page); db=B.pages.get(page)
print("a 有该页:", da is not None, " b 有该页:", db is not None)
if da and db:
    diffs=[i for i in range(0,len(da),4) if da[i:i+4]!=db[i:i+4]]
    print("差异字数:", len(diffs))
    for i in diffs[:12]:
        print("  +0x%03X  a=%s  b=%s" % (i, da[i:i+4].hex(), db[i:i+4].hex()))
print("最后 PC a=%08X b=%08X" % (a.mu.reg_read(16), b.mu.reg_read(16)))
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP
print("SP  a=0x%08X b=0x%08X" % (a.mu.reg_read(UC_ARM_REG_SP), b.mu.reg_read(UC_ARM_REG_SP)))
print("wfi a=%d b=%d  irq a=%d b=%d" % (a.wfi_count,b.wfi_count,a.irqs_taken,b.irqs_taken))
