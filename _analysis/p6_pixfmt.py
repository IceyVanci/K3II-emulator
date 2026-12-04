
import sys,re
sys.path.insert(0,r"_analysis")
from p6_lib import *
print("=== strings 0x26E0E00..0x26E1300 (PIXFMTTBL) ===")
for m in re.finditer(rb"[\x20-\x7e]{5,}", IMG[0x26E0E00-BASE:0x26E1300-BASE]):
    print("   %08X %r"%(m.start()+0x26E0E00, m.group().decode('latin1')))
print()
print("=== strings 0x26E1900..0x26E1B00 (STORE) ===")
for m in re.finditer(rb"[\x20-\x7e]{5,}", IMG[0x26E1900-BASE:0x26E1B00-BASE]):
    print("   %08X %r"%(m.start()+0x26E1900, m.group().decode('latin1')))
