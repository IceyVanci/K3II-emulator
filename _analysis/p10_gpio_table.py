
import sys, json, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=4000000)

def rd(a):
    try: return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
    except Exception: return None

LO, HI = 0x40B10000, 0x40B30000
pins = []          # (obj, reg, mask)
for a in range(LO, HI, 4):
    v = rd(a)
    if v is None or not (0xD0002000 <= v < 0xD0003000):
        continue
    obj = a - 0x14
    if obj < LO or obj + 0x28 > HI:
        continue
    mask = rd(obj + 0x24)
    if mask is None:
        continue
    pins.append((obj, v, mask))

# 只保留「位掩码是 1..0x80 的单比特」的项，这些才是引脚描述符
def single_bit(m):
    return m and (m & (m - 1)) == 0 and m <= 0x80

good = [p for p in pins if single_bit(p[2])]
byreg = collections.defaultdict(list)
for obj, reg, mask in good:
    byreg[reg].append((mask, obj))
print("descriptor candidates: %d, single-bit: %d, distinct regs: %d" % (len(pins), len(good), len(byreg)))
print()
print("reg         pins(bit)                      objs")
for reg in sorted(byreg):
    items = sorted(byreg[reg])
    bits = ",".join("%d" % (m.bit_length() - 1) for m, _ in items)
    print("0x%08X  n=%d  bits=%-24s first=0x%08X" % (reg, len(items), bits, items[0][1]))

json.dump({hex(k): [m for m, _ in sorted(v)] for k, v in byreg.items()},
          open("_analysis/p10_gpio_pins.json", "w"), indent=1)
print()
print("wrote _analysis/p10_gpio_pins.json")
