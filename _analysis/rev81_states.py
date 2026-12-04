
"""快速：看检查点里状态不是「等待」的任务是谁。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
from k3ii.host.probe import GuestCall
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
gc=GuestCall(c)
print("槽  状态  main        等待对象      vtable")
for slot in range(96):
    st=gc.task_state(slot)
    if st is None: break
    if st!=2:
        mn=gc.task_main(slot); wo=gc.task_wait_object(slot); arg=gc.task_arg(slot)
        vt=int.from_bytes(bytes(c.mu.mem_read(arg,4)),"little") if arg else 0
        print("%3d  %d   0x%08X 0x%08X 0x%08X"%(slot,st,mn or 0,wo or 0,vt))
