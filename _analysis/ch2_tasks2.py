
"""用正确的方法取任务 main，找落在 LV 模块（0x0266-0x0269）的任务。"""
import sys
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
    st=u8(a+0x3B)
    rows.append((n,ent,obj,vt,main,st))
print("已配置任务槽：%d"%len(rows))
hits=[r for r in rows if r[4] and 0x02660000<=r[4]<0x02690000]
print("main 落在 0x0266-0x0269 的任务：%d"%len(hits))
for n,ent,obj,vt,main,st in hits:
    print("   槽%-3d TCB=0x%08X main=0x%08X 状态=%s"%(n,TB+n*STR,main,st))
print("")
print("=== 全部 90 槽的 main 分布（按地址段）===")
import collections
seg=collections.Counter()
for r in rows:
    if r[4]: seg[r[4]>>20]+=1
for k,v in sorted(seg.items()):
    print("   0x%02X00000 段：%d 个任务"%(k,v))
