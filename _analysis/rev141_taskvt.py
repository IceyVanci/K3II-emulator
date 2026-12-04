
"""89 个任务的 arg->vtable 是否落在类 vtable 表区间（0x020D276C-0x020D4F20）？"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
from k3ii.host.probe import GuestCall
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
gc=GuestCall(c)
def u32(a):
    try: return int.from_bytes(bytes(c.mu.mem_read(a,4)),"little")
    except Exception: return None
hits=[]
for slot in range(96):
    st=gc.task_state(slot)
    if st is None: break
    arg=gc.task_arg(slot)
    if not arg: continue
    vt=u32(arg)
    if vt is None: continue
    if 0x020D276C <= vt < 0x020D4F20:
        hits.append((slot, arg, vt, gc.task_main(slot)))
print("vtable 落在类表区间的任务: %d 个"%len(hits))
for s,a,v,m in hits:
    print("   槽%2d arg=0x%08X vtable=0x%08X main=0x%08X"%(s,a,v,m or 0))
print("")
print("=== 所有任务的 vtable 分布 ===")
import collections
cnt=collections.Counter()
for slot in range(96):
    if gc.task_state(slot) is None: break
    arg=gc.task_arg(slot)
    if not arg: continue
    vt=u32(arg) or 0
    cnt[vt]+=1
for v,n in cnt.most_common(12):
    print("   0x%08X x%d"%(v,n))
