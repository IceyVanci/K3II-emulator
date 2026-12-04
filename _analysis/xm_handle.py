# -*- coding: utf-8 -*-
"""X-21：找出「谁持有显示任务的事件句柄」。

event_set 的用法是 event_set([p], 位)，p 指向一个保存句柄的槽。
所以「谁会给槽65/66/67 发事件」=「哪块内存里存着句柄 105/106/107」。
在检查点上全内存扫这几个值。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
cpu, _ = S.restore(data, S.read(os.path.join(root, "_checkpoints", "boot.k3s")),
                   mode="strict", with_devices=True)
mu = cpu.mu
OB = 0x40A01808
TARGETS = [104, 105, 106, 107, 108, 109]
OBJADDR = {OB + (h-1)*0x20: h for h in range(1, 500)}
REGIONS = [("SRAM", 0x3F000000, 0x41000000), ("DDR", 0x40000000, 0x48000000),
           ("IMG", 0x02000000, 0x03000000)]

def scan(lo, hi, vals, label):
    print("== %s 0x%08X-0x%08X 扫描 %s ==" % (label, lo, hi, vals))
    step = 0x1000
    hits = []
    for base in range(lo, hi, step):
        try:
            buf = bytes(mu.mem_read(base, min(step, hi-base)))
        except Exception:
            continue
        for off in range(0, len(buf) - 3, 4):
            v = int.from_bytes(buf[off:off+4], "little")
            if v in vals:
                hits.append((base+off, v))
    for a, v in hits:
        # 排除对象表自身 +0x08 的位置
        if OB <= a < OB + 0x4000 and (a - OB) % 0x20 == 8:
            continue
        ctx = ""
        if a in OBJADDR: ctx = "（对象 %d 的 +0x00）" % OBJADDR[a]
        print("   0x%08X = %d" % (a, v))
    print("   共 %d 处（已排除对象表自身的句柄字段）" % len([1 for a, v in hits
          if not (OB <= a < OB+0x4000 and (a-OB) % 0x20 == 8)]))
    return hits

scan(0x3F000000, 0x3F800000, set(TARGETS), "SRAM低")
scan(0x40000000, 0x40700000, set(TARGETS), "DDR低")
