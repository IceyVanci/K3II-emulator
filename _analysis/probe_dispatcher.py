
import sys, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
def W(a): return struct.unpack_from("<I", img, a-BASE)[0]
lit = 0x025CD64C + 8 + 0x98
print("literal @0x%08X = 0x%08X" % (lit, W(lit)))
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.run(max_ins=4000000)
def u32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a,4)),"little")
    except Exception: return None
g = W(lit)                 # 全局变量的地址（镜像里是字面量）
gv = u32(g)
print("global @0x%08X = %s" % (g, "0x%08X"%gv if gv is not None else "unmapped"))
if gv:
    p28 = u32(gv + 0x28)
    print("  [g+0x28] = %s" % ("0x%08X"%p28 if p28 is not None else "unmapped"))
    if p28:
        p = u32(p28 + 0xAC)
        print("  [[g+0x28]+0xAC] = %s" % ("0x%08X"%p if p is not None else "unmapped"))
