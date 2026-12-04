
"""看那 3 个「运行」状态的任务是谁，以及启动过程中任务状态的变化。"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from k3ii.engine import snapshot as S
from k3ii.host.probe import GuestCall
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
gc=GuestCall(c)
print("=== 状态 != 等待 的任务 ===")
for slot in range(96):
    st=gc.task_state(slot)
    if st is None: break
    if st!=2:
        mn=gc.task_main(slot); wo=gc.task_wait_object(slot)
        print("  槽%2d 状态=%-2s main=0x%08X 等待=0x%08X"%(slot,st,mn or 0,wo or 0))
print("")
print("=== 从复位跑，任务槽何时被填满 ===")
from k3ii.engine.cpu import Cpu
c2=Cpu(IMG, mode="strict", with_devices=True)
c2.timer_enable=True
def filled(cpu):
    n=0
    for s in range(96):
        try:
            v=int.from_bytes(bytes(cpu.mu.mem_read(0x409F8008+s*0xF0+0x3B,1)),"little")
        except Exception: break
        if v!=0: n+=1
    return n
marks=[1_000_000,3_539_094,5_000_000,10_000_000,50_000_000,100_000_000,500_000_000,1_200_000_000]
cur=0
for m in marks:
    if m<=cur: continue
    st=c2.run(max_ins=m)
    cur=m
    print("   ins=%-12d 已填任务槽 %d  (stop=%s)"%(m,filled(c2),st["stop_reason"]))
