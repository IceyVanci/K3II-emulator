
import sys,struct
sys.path.insert(0,r"_analysis")
from p6_lib import *
pairs=[(1280,800),(800,1280),(1024,768),(768,1024),(1280,720),(720,480),(640,480),(480,640),(720,240),(960,240),(640,240),(320,240),(800,480),(1280,480),(1600,1200)]
print("=== adjacent u32 pairs (w,h) with these resolutions ===")
for i in range(BASE, END-8, 4):
    a=u32(i); b=u32(i+4)
    if (a,b) in pairs:
        print("   %08X : %d x %d"%(i,a,b))
print()
print("=== 16-bit pairs ===")
for i in range(BASE, END-4, 2):
    a=u16(i); b=u16(i+2)
    if (a,b) in pairs:
        print("   %08X : %d x %d"%(i,a,b))
