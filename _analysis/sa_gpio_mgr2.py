
import sys, json
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin", "rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
st = cpu.run(max_ins=4000000)
print("stop", st.get("stop_reason"), "ins", st.get("instructions"))

MGR = 0x40457328
N = 0x13F
raw = bytes(cpu.mu.mem_read(MGR, N*12))
open("_analysis/sa_gpio_mgr.bin", "wb").write(raw)

def rd(a, n=4):
    try: return int.from_bytes(cpu.mu.mem_read(a, n), "little")
    except Exception: return None

pins = []
for k in range(N):
    f0 = int.from_bytes(raw[k*12+0:k*12+4], "little")
    f1 = int.from_bytes(raw[k*12+4:k*12+8], "little")
    obj = int.from_bytes(raw[k*12+8:k*12+12], "little")
    pins.append((k, f0, f1, obj))
print("entries with obj != 0: %d / %d" % (sum(1 for p in pins if p[3]), N))

objs = []
for k, f0, f1, obj in pins:
    if not obj: continue
    pos = rd(obj)
    w4 = rd(obj+4)
    b = [rd(obj+0x10+4*i) for i in range(5)]
    mask = rd(obj+0x24)
    objs.append({"num": k, "obj": obj, "vt": pos, "f4": w4, "f0": f0, "f1": f1,
                 "banks": b, "mask": mask})
json.dump(objs, open("_analysis/sa_gpio_objs.json", "w"), indent=1)

from collections import Counter
print("vtable histogram:", Counter(o["vt"] for o in objs))
rng = Counter()
for o in objs:
    d = o["banks"][0]
    rng["%08X" % (d & 0xFFFFF000) if isinstance(d, int) and d else "NULL"] += 1
print("bank0 page histogram:", rng)
print()
print("first 6 and last 6 registered pins:")
for o in objs[:6] + objs[-6:]:
    print("   num=%3d obj=0x%08X vt=0x%08X +04=%s banks=%s mask=0x%02X" % (
        o["num"], o["obj"], o["vt"] or 0, o["f4"],
        " ".join("%08X"%(x or 0) for x in o["banks"]), o["mask"] or 0))
print()
nums = [o["num"] for o in objs]
print("num range: %d..%d  count=%d" % (min(nums), max(nums), len(nums)))
missing = [k for k in range(min(nums), max(nums)+1) if k not in set(nums)]
print("gaps inside range: %s" % (missing[:40],))
