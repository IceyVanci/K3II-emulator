
import sys, json
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
rows = json.load(open("_analysis/w6_getters.json"))
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
s = c.run(max_ins=30_000_000)
print("ran ins=%d console=%d" % (s["instructions"], s["console_chars"]))
def rd(a):
    try: return int.from_bytes(c.mu.mem_read(a, 4), "little")
    except Exception: return None
print()
print("idx getter      guard_word  obj        vptr       typeinfo   name")
for r in rows:
    g = r["guard"]
    if not g or not (0x40000000 <= g < 0x41000000):
        continue
    w = rd(g)
    if w is None or w == 0:
        print("%3d 0x%08X  0x%08X  (not constructed)" % (r["idx"], r["getter"], w or 0))
        continue
    obj = w & ~1
    vptr = rd(obj)
    ti = rd(vptr - 4) if vptr else None
    name = ""
    if ti:
        np = rd(ti + 4)
        if np:
            try:
                b = bytes(c.mu.mem_read(np, 48)).split(b"\x00")[0]
                name = b.decode("latin-1", "replace")
            except Exception:
                name = "?"
    print("%3d 0x%08X  0x%08X  0x%08X  0x%08X  0x%08X %s" % (
        r["idx"], r["getter"], w, obj or 0, vptr or 0, ti or 0, name))
