
"""列出所有任务的状态与 main，找成像/采集相关任务（main 在 0x024C-0x025C）。"""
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
    st=u8(a+0x3B)
    rows.append((n,main,st,a))
print("任务数 %d"%len(rows))
stcnt=collections.Counter(r[2] for r in rows)
print("状态分布:", dict(stcnt), "（1=运行 2=等待 4=就绪 8=休眠）")
print("")
print("main 落在 0x024C0000-0x025C0000（成像/采集相关）的任务：")
for n,m,st,a in rows:
    if m and 0x024C0000<=m<0x025C0000:
        print("   槽%-3d TCB=0x%08X main=0x%08X 状态=%s"%(n,a,m,st))
print("")
print("休眠(8)或就绪(4)的任务：")
for n,m,st,a in rows:
    if st in (4,8):
        print("   槽%-3d TCB=0x%08X main=0x%08X 状态=%s"%(n,a,m or 0,st))
