
import sys; sys.path.insert(0,r"_analysis")
from p6_lib import *
print("=== struct at 0x02A47E1C (copied into LVDS SELA..P) ===")
for a in range(0x02A47E00,0x02A47E80,4):
    print("  %08X: %08X"%(a,u32(a)))
print()
print("=== func start before 0x266A53C ===")
for a,w in find_func_start(0x266A53C,0x4000)[-6:]:
    print("  push @ %08X"%a)
print()
print("=== 0x26C2C98 (called after LVDS init) ===")
show(0x26C2C98,0x80)
