
"""列出 89 个任务的 main 地址，找出落在 LV 模块 0x0266xxxx-0x0268xxxx 的任务。"""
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
TB=0x409F8008; ST=0xF0
print("%-4s %-10s %-10s %-6s %-10s %s"%("槽","TCB","main?","状态","desc","备注"))
hits=[]
for i in range(89):
    t=TB+i*ST
    st=u8(t+0x3B)
    desc=u32(t+0x40)
    main=u32(desc) if desc else None
    if main and 0x02660000<=main<0x02690000:
        hits.append((i,t,main,st))
for i,t,main,st in hits:
    print("  %-3d 0x%08X 0x%08X  %-6s"%(i,t,main,st))
print("落在 LV 模块（0x0266-0x0269）的任务数 =",len(hits))
print("")
print("全部任务 main 前 12 个（看分布）：")
seen=0
for i in range(89):
    t=TB+i*ST; desc=u32(t+0x40); main=u32(desc) if desc else None
    if main and seen<12:
        print("   槽%-3d main=0x%08X 状态=%s"%(i,main,u8(t+0x3B)))
        seen+=1
