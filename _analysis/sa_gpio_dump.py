
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin", "rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=4000000)
print("stop", st.get("stop_reason"), "ins", st.get("instructions"))

LO, HI = 0x40B1C000, 0x40B24000
buf = b""
for a in range(LO, HI, 4):
    try:
        buf += bytes(cpu.mu.mem_read(a, 4))
    except Exception as e:
        buf += b"\x00" * 4
open("_analysis/sa_gpio_tab.bin", "wb").write(buf)
print("dumped %d bytes 0x%08X..0x%08X -> _analysis/sa_gpio_tab.bin" % (len(buf), LO, HI))

# also record the pc / sp at stop, and dump a second window
try:
    print("pc=0x%08X" % cpu.mu.reg_read(15))
except Exception:
    pass
