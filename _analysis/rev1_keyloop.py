
"""检查按键接收循环 0x02518700 / 0x02518730 在启动里是否真的被执行。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_LR,UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu

IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
uc=c.mu
HITS=collections.Counter()
DAT=[]

def on_code(uc,address,size,user):
    if address in (0x02518700,0x02518730,0x0251871C,0x02518754,0x026CA4FC,0x026CA97C):
        HITS[(address, uc.reg_read(UC_ARM_REG_LR))]+=1
        if address==0x026CA4FC and len(DAT)<20:
            DAT.append((c.ins, uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_LR)))

def on_read(uc,access,address,size,value,user):
    pass

uc.hook_add(unicorn.UC_HOOK_CODE,on_code)
c.timer_enable=True
st=c.run(max_ins=1_200_000_000)
print("stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
print("")
print("关键点命中：")
for (a,lr),n in sorted(HITS.items()):
    print("   pc=0x%08X lr=0x%08X  x%d"%(a,lr,n))
if not HITS:
    print("   （一次都没有）")
print("")
print("0x026CA4FC（取数据）前若干次：")
for ins,r0,lr in DAT:
    print("   ins=%d r0=0x%08X lr=0x%08X"%(ins,r0,lr))
