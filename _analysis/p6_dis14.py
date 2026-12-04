
import sys; sys.path.insert(0,r"_analysis")
from p6_lib import *
print("=== literal pool words 0x24C4F80..0x24C5000 ===")
for a in range(0x24C4F80,0x24C5000,4):
    v=u32(a)
    print("  %08X: %08X"%(a,v))
print()
print("=== disasm 0x24C4A80..0x24C4B20 (accessors used by 0x26C2C98) ===")
show(0x24C4A80,0xA0)
