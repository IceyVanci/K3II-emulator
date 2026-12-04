
import sys, json
sys.path.insert(0, ".")
from k3ii.cli.intmap import collect
img = open("_analysis/p0_image.bin","rb").read()
d = collect(img, 4_000_000)
json.dump(d, open("_analysis/intmap.json","w",encoding="utf-8"), indent=1, ensure_ascii=False)
print("registered:", d["registered"])
print("with device hits:", [(r["irq"], [h["value"] for h in r["device_hits"]]) for r in d["interrupts"] if r["device_hits"]])
print("code only:", [r["irq"] for r in d["interrupts"] if r["code_words"] and not r["device_hits"]])
