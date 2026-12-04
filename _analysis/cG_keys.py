
import json
d=json.load(open("k3ii/board/k3ii.json"))
print("type", type(d).__name__)
if isinstance(d, dict):
    print("keys", list(d.keys()))
    for k,v in d.items():
        if isinstance(v, list):
            print(k, "len", len(v))
            if v: print("  first:", list(v[0].keys()) if isinstance(v[0],dict) else v[0])
