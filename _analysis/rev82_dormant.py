
"""槽 16 / 82 是「休眠」状态——看它们是被启动过又退出，还是从未启动。"""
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
for slot in (0,16,82,89):
    t=gc.tcb(slot)
    print("槽%2d: 状态=%s main=%s" % (slot, gc.task_state(slot), gc.task_main(slot)))
    print("       TCB+0x0C(arg)=0x%08X +0x4C(wait)=0x%08X +0xE0(sp)=0x%08X" % (
        u32(t+0x0C) or 0, u32(t+0x4C) or 0, u32(t+0xE0) or 0))
    sp=u32(t+0xE0)
    if sp:
        print("       保存帧: r0=0x%08X pc=0x%08X spsr=0x%08X" % (
            u32(sp) or 0, u32(sp+0x54) or 0, u32(sp+0x48) or 0))
    print("")
