
import sys, json
sys.path.insert(0, ".")
d = json.load(open("_analysis/intmap.json", encoding="utf-8"))
print("registered:", d["registered"])
print("with device hits:", [r["irq"] for r in d["interrupts"] if r["device_hits"]])
print("with code words only:", [r["irq"] for r in d["interrupts"] if r["code_words"] and not r["device_hits"]])
