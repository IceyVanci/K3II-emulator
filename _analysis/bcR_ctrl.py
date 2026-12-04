
"""对照实验：在开机完成检查点之后的窗口里，用**已知必然执行**的地址做对照，
   验证「LVS 相关入口 0 命中」不是钩子失效。"""
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
T={0x02139934:"tick ISR (对照)",0x02151A30:"idle loop (对照)",
   0x02672CE0:"LVS init",0x02674160:"LVS update call",0x026657FC:"display consume",
   0x02667160:"display request",0x02714F18:"display arm",0x02714F54:"display start-work",
   0x02714E1C:"display task66 main"}
h={k:0 for k in T}
def probe(uc,address,size,user):
    if address in h: h[address]+=1
c.mu.hook_add(unicorn.UC_HOOK_CODE, probe)
c.timer_enable=True
c._stop_reason=""
st=c.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=c.ins+20_000_000)
print("窗口：ins 到 %d，stop=%s，ticks=%d"%(st["instructions"],st["stop_reason"],st["timer_ticks"]))
for a in sorted(T,key=lambda x:T[x]):
    print("   %-24s 0x%08X  %d"%(T[a],a,h[a]))
