
import sys; sys.path.insert(0,r"_analysis")
from p6_lib import *
print("=== around 0x26C2560 (caller of LVDS bit0 setter) ===")
show(0x26C2530,0x90)
print()
print("=== around 0x26C2880 (caller of bit20 setter) ===")
show(0x26C2870,0x90)
