
"""哪个任务的入口在 0x0200xxxx-0x02020000（启动/初始化区）？"""
import sys
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
from k3ii.host.probe import GuestCall
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
gc=GuestCall(c)
rows=[]
for slot in range(96):
    st=gc.task_state(slot)
    if st is None: break
    m=gc.task_main(slot)
    if m: rows.append((slot,st,m))
print("有入口的任务: %d 个"%len(rows))
lo=[r for r in rows if 0x02000000 <= r[2] < 0x02030000]
print("入口在 0x0200xxxx-0x0202xxxx: %d 个"%len(lo))
for s,st,m in lo:
    print("   槽%2d 状态=%d main=0x%08X"%(s,st,m))
print("")
import collections
reg=collections.Counter((m>>16)<<16 for _,_,m in rows)
print("入口按 64KB 页分布（前 12）:")
for k,n in reg.most_common(12):
    print("   0x%08X 区  %d 个"%(k,n))
