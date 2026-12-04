
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
found=[]
def on(uc,a,s,u):
    if uc.reg_read(UC_ARM_REG_CPSR) & 0x20:
        try: hw=int.from_bytes(bytes(uc.mem_read(a,2)),"little")
        except Exception: return
        if hw in (0xBF30, 0xBF20, 0xBF10, 0xBF40):
            if len(found)<20: found.append((c.ins, a, hw))
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,on)
c.run(max_ins=20_000_000)
c.mu.hook_del(h)
names={0xBF30:"wfi",0xBF20:"wfe",0xBF10:"yield",0xBF40:"sev"}
print("20M 条内执行到的 Thumb 等待指令: %d 条" % len(found))
for ins,pc,hw in found:
    print("   ins=%-9d pc=0x%08X %s" % (ins,pc,names.get(hw,"?")))
print()
# 统计 ARM 模式 WFI（引擎认识的那些）与 Thumb 状态指令总量
c2=Cpu(img,mode="strict",with_devices=True); c2.timer_enable=True
tcount=0
def on2(uc,a,s,u):
    global tcount
    if uc.reg_read(UC_ARM_REG_CPSR) & 0x20: tcount+=1
h2=c2.mu.hook_add(unicorn.UC_HOOK_CODE,on2)
st=c2.run(max_ins=20_000_000)
c2.mu.hook_del(h2)
print("20M 条里 Thumb 状态执行了 %d 条 (%.2f%%)，wfi_count=%d，停止原因=%s" % (
    tcount, 100.0*tcount/20_000_000, c2.wfi_count, st["stop_reason"]))
