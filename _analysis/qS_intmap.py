
import json
d = json.load(open("_analysis/intmap.json"))
print("keys:", list(d))
for k in ("instructions", "stop_reason", "base_ptr_literal", "base_ptr_value", "table_base", "default_target"):
    print("  %-18s %s" % (k, d.get(k)))
its = d["interrupts"]
print("interrupts type:", type(its), "len:", len(its))
if isinstance(its, list):
    for e in its[:6]:
        print("   sample:", e)
    print("   count:", len(its))
    # 找 27
    for e in its:
        s = json.dumps(e, ensure_ascii=False)
        if "\"27\"" in s or ": 27" in s or "27," in s:
            print("   entry27?", s[:200])
            break
elif isinstance(its, dict):
    for k in list(its)[:10]:
        print("   ", k, its[k])
    for k in ("27", "0x1B", "29", "30"):
        if k in its:
            print("   ", k, "->", its[k])
inst = d.get("installed")
print("installed:", type(inst), len(inst) if hasattr(inst, "__len__") else inst)
if isinstance(inst, (list, dict)):
    print("   sample:", json.dumps(inst if isinstance(inst, dict) else inst[:8], ensure_ascii=False)[:600])
