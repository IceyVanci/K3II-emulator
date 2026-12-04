
"""抓所有 wait_event 调用的 (r0,r1)，用来确定槽 66 等的是哪个事件。"""
import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
rec=[]
def probe(uc,address,size,user):
    if address==0x0213E97C:
        rec.append((uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_R1), c.ins))
c.mu.hook_add(unicorn.UC_HOOK_CODE, probe)
st=c.run(max_ins=4_000_000)
print("stop=%s ins=%d  wait_event 调用 %d 次"%(st["stop_reason"],st["instructions"],len(rec)))
cnt=collections.Counter((r0,r1) for r0,r1,_ in rec)
print("(r0,r1) 分布（前 25）：")
for (r0,r1),n in cnt.most_common(25):
    print("   r0=%-6d r1=%-6d  x%d"%(r0,r1,n))
print("")
print("前 40 次调用：")
for r0,r1,ins in rec[:40]:
    print("   ins=%-10d r0=%-6d r1=%d"%(ins,r0,r1))
