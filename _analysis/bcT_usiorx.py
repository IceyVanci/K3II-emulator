
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
LO,HI=0x30080000,0x30081000
hits={}
def onread(uc,access,address,size,value,user):
    if LO<=address<HI:
        pc=uc.reg_read(UC_ARM_REG_PC)
        k=(address,pc)
        hits[k]=hits.get(k,0)+1
def onwrite(uc,access,address,size,value,user):
    pass
c.mu.hook_add(unicorn.UC_HOOK_MEM_READ, onread)
c.timer_enable=True
c._stop_reason=""
st=c.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=c.ins+20_000_000)
print("窗口 stop=%s ticks=%d"%(st["stop_reason"],st["timer_ticks"]))
print("usio 读点（20M 窗口）：%d 个不同 (地址,PC)"%len(hits))
for (a,pc),n in sorted(hits.items(), key=lambda x:-x[1])[:25]:
    ch=(a-LO)>>4
    print("   addr=0x%08X ch=%d off=0x%02X  pc=0x%08X  x%d"%(a,ch+1,(a-LO)&0xF,pc,n))
if not hits:
    # 补一个对照：确认读钩子本身有效
    print("（无读点；下面用已知被读的寄存器做对照）")
