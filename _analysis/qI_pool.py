
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=4000000)
print("stop", st["stop_reason"], "ins", st["instructions"])

def rd(a):
    try: return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
    except Exception: return None
def rbytes(a, n):
    try: return bytes(cpu.mu.mem_read(a, n))
    except Exception: return b""

print()
print("index  addr        name(16)          state entry       next      prev")
for n in range(0, 26):
    a = 0x409F8008 + n * 0xF0
    nm = rbytes(a + 0x1C, 16).split(b"\x00")[0]
    try:
        nm_s = nm.decode("latin-1")
    except Exception:
        nm_s = "?"
    state = rbytes(a + 0x3B, 1)
    sv = state[0] if state else -1
    print("  %2d  0x%08X  %-16s  0x%02X   0x%08X  0x%08X  0x%08X" % (
        n, a, nm_s, sv, rd(a + 0x24) or 0, rd(a) or 0, rd(a + 4) or 0))
