
import sys, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
s = c.run(max_ins=30_000_000)
print("ins=%d console=%d" % (s["instructions"], s["console_chars"]))

targets = {0x026C2550: "display_init", 0x0266A4D0: "disp_fn", 0x0266A53C: "disp_mid"}
for t, name in targets.items():
    tb = struct.pack("<I", t)
    found = []
    # 扫 DRAM 0x40000000..0x40C00000 与 0x40200000..
    for lo, hi in ((0x40000000, 0x40D00000), (0x40300000, 0x40310000)):
        a = lo
        while a < hi:
            try:
                chunk = bytes(c.mu.mem_read(a, 0x1000))
            except Exception:
                a += 0x1000
                continue
            idx = 0
            while True:
                i = chunk.find(tb, idx)
                if i < 0: break
                v = a + i
                if v not in found:
                    found.append(v)
                idx = i + 1
            a += 0x1000
    print("  %-14s 0x%08X -> runtime refs: %s" % (name, t, [hex(x) for x in found[:8]]))
