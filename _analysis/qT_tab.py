
import json
d = json.load(open("_analysis/intmap.json"))
for e in d["interrupts"]:
    if e["irq"] in (27, 29, 30, 0, 5):
        print(e)
print("total entries:", len(d["interrupts"]), "installed:", sum(1 for e in d["interrupts"] if e["installed"]))
