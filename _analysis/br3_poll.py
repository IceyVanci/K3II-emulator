
"""稳态 2,000 万条窗口：全设备读/写普查（谁是轮询面？）"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def isdev(a):
    return ((0x20000000<=a<0x30000000) or (0x30000000<=a<0x40000000) or
            (0xC0000000<=a<0xE0000000) or (0xF8000000<=a<0xFFFF0000))
R=collections.Counter(); W=collections.Counter()
def onr(uc,access,address,size,value,user):
    if isdev(address): R[address]+=1
def onw(uc,access,address,size,value,user):
    if isdev(address): W[address]+=1
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onr)
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE,onw)
c.timer_enable=True; c._stop_reason=""
st=c.run(max_ins=c.ins+20_000_000)
print("stop=%s ticks=%d"%(st["stop_reason"],st["timer_ticks"]))
print("")
print("=== 稳态设备读 top 20（地址 x 次数）===")
for a,n in R.most_common(20): print("   0x%08X  x%d"%(a,n))
print("总读次数 %d，不同地址 %d"%(sum(R.values()),len(R)))
print("")
print("=== 稳态设备写 top 20 ===")
for a,n in W.most_common(20): print("   0x%08X  x%d"%(a,n))
print("总写次数 %d，不同地址 %d"%(sum(W.values()),len(W)))
