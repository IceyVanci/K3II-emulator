
import json
objs = json.load(open("_analysis/sa_gpio_objs.json"))
by = {o["num"]: o for o in objs}
print("registry cross-check (entry+8 -> object):")
for k in list(range(54, 62)) + [194]:
    o = by.get(k)
    if not o: print("  num %3d : NOT REGISTERED" % k); continue
    print("  num %3d : obj=0x%08X vt=0x%08X banks=%s mask=0x%02X  entry.f0=%d entry.f1=%d" % (
        k, o["obj"], o["vt"], " ".join("%08X"%x for x in o["banks"]), o["mask"], o["f0"], o["f1"]))
print()
print("vtable 0x02A58B3C count check:", sum(1 for o in objs if o["vt"] == 0x02A58B3C))
print("registry size 0x13F =", 0x13F)
