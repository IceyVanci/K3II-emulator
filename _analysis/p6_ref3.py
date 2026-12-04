
import sys
sys.path.insert(0,r"_analysis")
from p6_lib import *
print("words with value in 0x2666000..0x2666800:")
for a in range(BASE,END-4,4):
    v=u32(a)
    if 0x2666000<=v<0x2666800:
        print("   %08X -> %08X"%(a,v))
print()
print("=== disasm 0x2665F00..0x2666070 ===")
show(0x2665F00,0x170)
