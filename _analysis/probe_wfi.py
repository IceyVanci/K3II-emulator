
import sys
sys.path.insert(0, ".")
from k3ii.engine import cpsr
img = open("_analysis/p0_image.bin","rb").read()
w = cpsr.scan_wait(img, 0x02000000)
print("WFI/WFE sites:", len(w), ["0x%08X"%a for a in sorted(w)[:10]])
