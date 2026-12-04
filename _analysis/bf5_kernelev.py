
"""全启动窗口：抓内核等待/唤醒相关入口的调用参数。"""
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
T={0x0213E97C:"wait_event",
   0x0213EBA4:"set_event",
   0x0213F068:"generic_wake",
   0x0213F3D8:"block_prim",
   0x0212A840:"cond_or",
   0x0212A9AC:"cond_and",
   0x0213E97C+0:"W"}
rec=collections.defaultdict(list)
def probe(uc,address,size,user):
    if address in T:
        rec[address].append((uc.reg_read(UC_ARM_REG_R0),uc.reg_read(UC_ARM_REG_R1),
                             uc.reg_read(UC_ARM_REG_R2),c.ins))
c=Cpu(IMG, mode="strict", with_devices=True)
c.timer_enable=True
c.mu.hook_add(unicorn.UC_HOOK_CODE,probe)
st=c.run(max_ins=1_200_000_000)
print("ins=%d stop=%s"%(st["instructions"],st["stop_reason"]))
for a in sorted(rec):
    lst=rec[a]
    print("")
    print("=== %s 0x%08X : %d 次 ==="%(T[a],a,len(lst)))
    cnt=collections.Counter((r0,r1) for r0,r1,r2,_ in lst)
    for (r0,r1),n in cnt.most_common(12):
        print("    r0=%-8d r1=%-8d x%d"%(r0,r1,n))
