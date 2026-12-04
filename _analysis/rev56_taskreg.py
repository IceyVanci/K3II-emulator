
"""rev56：按 main 地址分区段统计 89 个任务，找可能启动图形/UI 的任务。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
def u32(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    except Exception: return None
TB=0x409F8008
rows=[]
for i in range(96):
    t=TB+i*0xF0
    st=u8(t+0x3B)
    if st is None: break
    arg=u32(t+0x0C)
    main=None
    if arg:
        vt=u32(arg)
        if vt: main=u32(vt+8)
    rows.append((i,st,arg,main,u32(t+0x4C)))
REG=[(0x024B0000,0x02500000,"DPU/显示驱动区"),
     (0x02500000,0x02600000,"驱动层"),
     (0x02600000,0x02680000,"LV/应用区"),
     (0x02680000,0x02700000,"应用区2"),
     (0x02700000,0x02800000,"库层"),
     (0x02800000,0x02900000,"底层/图像处理"),
     (0x02090000,0x020B0000,"交换机"),
     (0x02130000,0x02160000,"内核"),
     (0x02470000,0x02480000,"SwitchTestMode")]
byreg=collections.defaultdict(list)
for i,st,arg,main,wo in rows:
    hit=None
    if main:
        for lo,hi,name in REG:
            if lo<=main<hi: hit=name; break
    byreg[hit].append((i,st,main,wo))
for k in sorted(byreg, key=lambda x: (x is None, x)):
    v=byreg[k]
    print("%-16s %d 个任务"%((k or "其他"),len(v)))
    for i,st,main,wo in v[:12]:
        print("     槽%2d 状态=%d main=0x%08X 等待=0x%08X"%(i,st,main or 0,wo or 0))
