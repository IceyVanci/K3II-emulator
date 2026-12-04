
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
for a in (0x0262768E, 0x026287A6, 0x02675422, 0x0279C6CD, 0x020D147F, 0x020D168F, 0x020D1F62, 0x02666045):
    print("0x%08X: %r" % (a, img[a-BASE-30:a-BASE+70]))
    print()
