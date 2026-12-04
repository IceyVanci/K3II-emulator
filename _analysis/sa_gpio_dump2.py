
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin", "rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=4000000)
print("stop", st.get("stop_reason"), "ins", st.get("instructions"))

def dump(lo, hi, path):
    buf = bytearray()
    for a in range(lo, hi, 4):
        try: buf += bytes(cpu.mu.mem_read(a, 4))
        except Exception: buf += b"\x00"*4
    open(path, "wb").write(bytes(buf))
    print("dumped 0x%08X..0x%08X (%d bytes) -> %s" % (lo, hi, len(buf), path))

dump(0x40400000, 0x40420000, "_analysis/sa_gpio_lo.bin")
dump(0x40900000, 0x40C00000, "_analysis/sa_gpio_hi.bin")

# pin manager singleton
mgr = int.from_bytes(cpu.mu.mem_read(0x404099E4, 4), "little")
print("pin manager @ 0x%08X" % mgr)
try:
    head = cpu.mu.mem_read(mgr, 0x40)
    print("manager first 0x40 bytes:", head.hex())
except Exception as e:
    print("read fail", e)
# semaphore object
for a in (0x40479534, 0x40479544, 0x40479604):
    try:
        print("sem 0x%08X: %s" % (a, cpu.mu.mem_read(a, 16).hex()))
    except Exception as e:
        print("sem 0x%08X fail %s" % (a, e))
