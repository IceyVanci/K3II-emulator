
"""找出入口落在交换机区的任务（0x02090000-0x020B0000），它对按键目标很关键。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
from k3ii.host.probe import GuestCall
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
gc=GuestCall(c)
print("任务槽  状态  main        等待对象      区")
for slot in range(96):
    st=gc.task_state(slot)
    if st is None: break
    mn=gc.task_main(slot); wo=gc.task_wait_object(slot)
    reg=""
    if mn and 0x02090000<=mn<0x020B0000: reg="  ★交换机区"
    elif mn and 0x02660000<=mn<0x02690000: reg="  ★显示/UI区"
    if reg:
        print("  %2d    %d   0x%08X  0x%08X%s"%(slot,st,mn or 0,wo or 0,reg))
print("")
print("=== 交换机区任务的 arg / vtable ===")
for slot in range(96):
    st=gc.task_state(slot)
    if st is None: break
    mn=gc.task_main(slot)
    if mn and 0x02090000<=mn<0x020B0000:
        arg=gc.task_arg(slot)
        vt=int.from_bytes(bytes(c.mu.mem_read(arg,4)),"little") if arg else 0
        print("  槽%d arg=0x%08X vtable=0x%08X main=0x%08X"%(slot,arg or 0,vt,mn))
