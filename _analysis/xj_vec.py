# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
cpu, _ = S.restore(data, S.read(os.path.join(root, "_checkpoints", "boot.k3s")),
                   mode="strict", with_devices=True)
mu = cpu.mu
def r32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), "little")
    except Exception: return -1
p = r32(0x404A7A8C)
print("全局 [0x404A7A8C] = 0x%08X" % p)
for i in range(0, 10):
    v = r32(p + i*4)
    print("  表[%d] = 0x%08X%s" % (i, v, "  <- 镜像内" if BASE <= v < BASE+len(data) else ""))
