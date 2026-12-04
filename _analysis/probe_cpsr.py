
import sys
sys.path.insert(0, ".")
from k3ii.engine import cpsr
img = open("_analysis/p0_image.bin","rb").read()
sites = cpsr.scan(img, 0x02000000)
print("sites:", len(sites))
print("0x02151EE4:", sites.get(0x02151EE4))
print("cond_holds(0xE,0):", cpsr.cond_holds(0xE, 0))
# expected: mask=1, reg form, rm=3
