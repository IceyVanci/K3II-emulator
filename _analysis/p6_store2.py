
import sys
sys.path.insert(0,r"_analysis")
from p6_lib import *
print("words pointing into 0x26E1900..0x26E1D00:")
for a in range(BASE,END-4,4):
    v=u32(a)
    if 0x26E1900<=v<0x26E1D00:
        print("   %08X -> %08X"%(a,v))
print()
print("words pointing into 0x26E0E00..0x26E1300:")
for a in range(BASE,END-4,4):
    v=u32(a)
    if 0x26E0E00<=v<0x26E1300:
        print("   %08X -> %08X"%(a,v))
