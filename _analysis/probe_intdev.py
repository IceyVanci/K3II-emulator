
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
st = cpu.run(max_ins=4000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
def u32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a,4)),"little")
    except Exception: return None
tb = u32(0x02152224)
WINDOWS = [(0x30080000, "usio"), (0xC6000000, "blk_c600"), (0xC7000000, "blk_c700"),
           (0x20000000, "blk200x"), (0xF8100000, "clk"), (0x30010000, "blk3001"),
           (0xD0000000, "gpio"), (0x20040000, "ddr")]
def where(v):
    if v is None: return None
    for base, name in WINDOWS:
        if base <= v < base + 0x10000: return name
    return None
print("=== per-record device-address hits (irq 0..31) ===")
for i in range(0x20, 0x40):
    e = tb + i*64
    hits = []
    for j in range(16):
        v = u32(e + j*4)
        w = where(v)
        if w: hits.append(("+%02X"%(j*4), "0x%08X"%v, w))
    if hits:
        print("  irq %-2d (idx 0x%02X): %s" % (i-0x20, i, hits))
