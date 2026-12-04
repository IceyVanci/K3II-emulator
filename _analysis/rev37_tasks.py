
"""列出全部 89 个任务的 main 地址，找出显示/UI 模块的任务。"""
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
    obj=u32(t+0x0C)
    main=None
    if obj:
        try: main=u32(obj+8)
        except Exception: pass
    rows.append((i,st,obj,main,u32(t+0x4C)))
print("槽  状态  obj         main        等待对象")
def region(a):
    if a is None: return "?"
    if 0x02660000<=a<0x02690000: return "★显示/UI区"
    if 0x02670000<=a<0x02680000: return "LV区"
    if 0x02090000<=a<0x020B0000: return "交换机区"
    if 0x0027_0000<=a<0x02800000: return ""
    return ""
for i,st,obj,main,wo in rows:
    r=region(main)
    flag=" ★" if r else ""
    print("%3d  %d 0x%08X 0x%08X 0x%08X%s %s"%(i,st,obj or 0,main or 0,wo or 0,flag,r))
print("")
print("=== 统计 ===")
print("  任务数:",len(rows))
cnt=collections.Counter(st for _,st,_,_,_ in rows)
print("  状态分布:",dict(cnt))
disp=[r for r in rows if r[3] and 0x02660000<=r[3]<0x02690000]
print("  main 落在显示/UI 区(0x0266-0x0269)的任务: %d 个"%len(disp))
for i,st,obj,main,wo in disp:
    print("     槽%d 状态=%d main=0x%08X 等待对象=0x%08X"%(i,st,main,wo or 0))
