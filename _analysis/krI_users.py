
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def sext(v,b): return v-(1<<b) if v&(1<<(b-1)) else v
calls={}
for o in range(0,N-3,4):
    w=struct.unpack_from("<I",IMG,o)[0]
    if (w & 0x0F000000)==0x0B000000 and (w & 0xF0000000)!=0xF0000000:
        t=BASE+o+8+(sext(w&0xFFFFFF,24)<<2)
        calls.setdefault(t,[]).append(BASE+o)
T=[(0x025186FC,"getc 收1字节"),(0x02518734,"xfer 送1读1"),(0x025188D0,"read_reg"),
   (0x02518934,"clr_bits"),(0x02518B10,"set_bits"),(0x02518B84,"write_reg(值)"),
   (0x025189A8,"probe 读5寄存器"),(0x02518BEC,"init 写28寄存器"),(0x02518698,"chan_close"),
   (0x02518770,"pin_ctrl"),(0x02518864,"chan_reset"),(0x02518778,"bitwriter 0/1/2")]
print("%-10s %-18s %s"%("地址","函数","调用点"))
for t,name in T:
    print("%-10s %-18s %s" % ("0x%08X"%t, name, ", ".join("0x%08X"%a for a in calls.get(t,[])) or "（无直接 BL）"))
print("")
print("=== 按 64KB 模块段统计（仅端口类方法被谁用）===")
from collections import Counter
cnt=Counter()
for t,name in T:
    for a in calls.get(t,[]):
        cnt[a & ~0xFFFF]+=1
for seg,n in sorted(cnt.items()):
    print("   0x%08X 段: %d 处"%(seg,n))
