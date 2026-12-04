
"""列出 89 个任务的 main 地址，按段归类，找可能的 UI 任务。"""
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
TB=0x409F8008; STR=0xF0
rows=[]
for n in range(90):
    a=TB+n*STR
    ent=u32(a+0x24)
    if not ent: continue
    obj=u32(a+0x0C); vt=u32(obj) if obj else None
    main=u32(vt+8) if vt else None
    rows.append((n,main,u8(a+0x3B)))
print("任务槽 %d 个"%len(rows))
seg=collections.Counter()
for n,m,st in rows:
    if m: seg[m>>20]+=1
print("main 段分布:", dict(sorted(seg.items())))
print("")
print("全部任务（槽 / main / 状态）：")
for n,m,st in rows:
    print("   槽%-3d main=0x%08X 状态=%s"%(n,m or 0,st))
