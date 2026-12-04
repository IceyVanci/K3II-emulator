
"""全启动窗口计数：显示管理器单例与它的虚表方法，在正常开机里到底跑了哪些。"""
import sys
sys.path.insert(0,".")
import unicorn
from k3ii.engine.cpu import Cpu
IMG=open("_analysis/p0_image.bin","rb").read()
T={0x0271FFA8:"getter(display manager)",0x0271FF40:"vt[0]",0x0272025C:"vt[1]",
   0x0271FFF0:"vt[2]",0x027200A8:"vt[3]",0x02720124:"vt[4]",0x027201C4:"vt[5]",
   0x024FB328:"vt[8]",0x024FB340:"vt[9]",0x024FB120:"vt[10]",0x024FB164:"vt[12]",
   0x024FB26C:"vt[14]",0x024FB1A4:"vt[19]",0x024FB2D0:"vt[20]",
   0x027438BC:"vt[23]",0x02743934:"vt[24]",0x02743964:"vt[25]",
   0x022EC418:"对照 main",0x02139934:"对照 tick ISR"}
h={k:0 for k in T}
def probe(uc,address,size,user):
    if address in h: h[address]+=1
c=Cpu(IMG, mode="strict", with_devices=True)
c.mu.hook_add(unicorn.UC_HOOK_CODE, probe)
c.timer_enable=True
st=c.run(max_ins=1_200_000_000)
print("ins=%d stop=%s ticks=%d"%(st["instructions"],st["stop_reason"],st["timer_ticks"]))
for a in sorted(T,key=lambda x:T[x]):
    print("  %-26s 0x%08X  %d"%(T[a],a,h[a]))
