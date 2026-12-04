
import sys; sys.path.insert(0,r"_analysis")
from p6_lib import *
for a,n,label in [(0x24C5840,0xA0,"LHSADD/LHSIZE setters"),(0x24E11C0,0x40,"width/height getters"),(0x266A4F0,0x80,"caller of LVDS init")]:
    print("=== %s @%08X ==="%(label,a)); show(a,n); print()
