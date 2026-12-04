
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
print("2nd-level table base = 0x%08X" % (tb if tb else 0))
if tb:
    code = lambda v: v is not None and 0x02000000 <= v < 0x0300F000
    rows = []
    for i in range(0x20, 0x40):
        e = tb + i*64
        body = [u32(e+j*4) for j in range(0,16)]
        hit = [(j*4, v) for j, v in enumerate(body) if code(v)]
        if hit:
            rows.append((i-0x20, i, hit))
    print("IRQ entries with a code pointer somewhere in the 64-byte record:")
    for irq, idx, hit in rows:
        print("   irq %-2d (idx 0x%02X): %s" % (irq, idx, ["+%02X=0x%08X"%(o,v) for o,v in hit]))
    print("total:", len(rows))
