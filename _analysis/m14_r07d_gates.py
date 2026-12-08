
# -*- coding: utf-8 -*-
"""m14_r07d —— 切换块的 4 个门禁：折叠前后各读一次。"""
import os, sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from k3ii.host.display_bringup import DisplayBringup
from k3ii.host.keypad import KeyPad

def snap(cpu, br, label):
    mu=cpu.mu
    def u32(a):
        try: return int.from_bytes(bytes(mu.mem_read(a,4)),"little")
        except Exception: return None
    cur_ptr=br.call(0x021280B0, limit=200_000)     # 返回指向"当前任务"单元格的指针
    tcb=u32(cur_ptr) if cur_ptr else None
    flags=u32(tcb+0x80) if tcb else None
    ga=br.call(0x0212BCE0, limit=200_000)
    gb=br.call(0x0212BC90, limit=200_000)
    # 也读一下 TCB 的 +0x80 邻域，便于判断是位标志还是计数
    neigh=[u32(tcb+0x78+i*4) for i in range(6)] if tcb else []
    print("%s：当前任务指针=0x%08X  TCB=0x%08X  [+0x80]=0x%08X  bit1=%d  门禁A=%r 门禁B=%r"
          % (label, cur_ptr or 0, tcb or 0, flags or 0, ((flags or 0)>>1)&1, ga, gb))
    print("        TCB +0x78..+0x8C: %s" % (" ".join("0x%08X"%(v or 0) for v in neigh),))
    return flags

cpu,_=profiles.build("P-resume")
br=DisplayBringup(cpu)
f0=snap(cpu, br, "折叠前")
kp=KeyPad(cpu); kp.press("KEY91"); res=kp.collapse(2)
print("折叠：returned=%s bit=%s" % (res.get("returned"), res.get("bit")))
f1=snap(cpu, br, "折叠后")
print()
print("结论：+0x80 的 bit1 在折叠前后 = %d -> %d（若后变为 1，说明切换被「禁抢占/临界区」位挡住）"
      % (((f0 or 0)>>1)&1, ((f1 or 0)>>1)&1))
