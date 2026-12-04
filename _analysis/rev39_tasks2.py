
"""正确列出 89 个任务的 main（按 thunk 0x0270C1DC 的取法：main = [[arg]+8]）。"""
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
    main=None; vt=None
    if arg:
        vt=u32(arg)
        if vt: main=u32(vt+8)
    rows.append((i,st,arg,vt,main,u32(t+0x4C)))
print("槽 状态  arg         vtable     main        等待对象")
disp=[]
for i,st,arg,vt,main,wo in rows:
    mark=""
    if main and 0x02660000<=main<0x02690000: mark="  ★显示/UI"; disp.append((i,st,main,wo))
    elif main and 0x02670000<=main<0x02680000: mark="  ★LV"
    print("%3d %d 0x%08X 0x%08X 0x%08X 0x%08X%s"%(i,st,arg or 0,vt or 0,main or 0,wo or 0,mark))
print("")
print("任务数:",len(rows),"状态分布:",dict(collections.Counter(r[1] for r in rows)))
print("main 在显示/UI区(0x0266-0x0269)的任务: %d 个"%len(disp))
for i,st,main,wo in disp:
    print("   槽%d 状态=%d main=0x%08X 等待对象=0x%08X"%(i,st,main,wo or 0))
