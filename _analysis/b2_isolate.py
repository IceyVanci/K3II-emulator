
# -*- coding: utf-8 -*-
"""B-2 之前先做一次隔离实验：A9 单独再跑 5 万条，会不会改 0xC0001FFC？"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin")
CK = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
cpu, _ = S.restore(open(IMG, "rb").read(), S.read(CK), mode="strict", with_devices=True)
uc = cpu.mu
u32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
print("恢复后: 0xC0001FFC=0x%08X  0xC0001FF8=0x%08X  ins=%d" % (u32(0xC0001FFC), u32(0xC0001FF8), cpu.ins))
cpu._stop_reason = ""
before = cpu.ins
st = cpu.run(max_ins=cpu.ins + 50_000)
print("A9 再跑 %d 条: stop=%s" % (cpu.ins-before, st.get("stop_reason")))
print("之后:   0xC0001FFC=0x%08X  0xC0001FF8=0x%08X" % (u32(0xC0001FFC), u32(0xC0001FF8)))
print("A9 内存里 0x01000000 是否已映射:", end=" ")
try:
    uc.mem_read(0x01000000, 4); print("是")
except Exception: print("否")
print("0x00100000 是否已映射:", end=" ")
try:
    uc.mem_read(0x00100000, 4); print("是")
except Exception: print("否")
