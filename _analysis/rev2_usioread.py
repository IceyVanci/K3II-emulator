
"""确认按键接收路径读的到底是哪个物理地址，以及返回了什么字节。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_LR,UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu

IMG=open("_analysis/p0_image.bin","rb").read()
c=Cpu(IMG, mode="strict", with_devices=True)
uc=c.mu
LOG=[]
def on_read(uc,access,address,size,value,user):
    if 0x30080000<=address<0x30081000:
        pcv=uc.reg_read(UC_ARM_REG_PC); lr=uc.reg_read(UC_ARM_REG_LR)
        if (0x02518700<=lr<0x02518800) or (0x02518B00<=lr<0x02518C00):
            LOG.append((c.ins,address,size,pcv,lr))
uc.hook_add(unicorn.UC_HOOK_MEM_READ,on_read)
c.timer_enable=True
st=c.run(max_ins=1_200_000_000)
print("stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
print("按键路径的 USIO 读：%d 次"%len(LOG))
for ins,addr,size,pcv,lr in LOG[:24]:
    print("   ins=%-10d 读 0x%08X size=%d pc=0x%08X lr=0x%08X"%(ins,addr,size,pcv,lr))
# 顺便看 usio 设备里 +0x13 和 +0x2C 的实际值
dev=None
for d in c.devices:
    if getattr(d,"name","")=="usio": dev=d
if dev:
    print("")
    print("usio 设备状态：")
    print("   mem[0x13] = 0x%02X  (bit2=%d)"%(dev.mem[0x13], (dev.mem[0x13]>>2)&1))
    print("   mem[0x5D] = 0x%02X  (bit2=%d)"%(dev.mem[0x5D], (dev.mem[0x5D]>>2)&1))
    print("   tx_count = %d, text = %r"%(dev.tx_count, dev.get_text()[:40]))
