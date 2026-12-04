
import re,sys
sys.path.insert(0,r"_analysis")
from p6_lib import *
strs=[(m.start()+BASE, m.group().decode('latin1')) for m in re.finditer(rb"[\x20-\x7e]{4,}", IMG)]
print("total strings:",len(strs))
kws=["dpu","disp","screen","canvas","vram","fbuf","framebuf","pixel","rgb","yuv","b2y","hsync","vsync","dotclk","pclk","bias","draw","blit","stride","line","width","height","bpp","plane","layer","alpha","blend","icon","font","menu","gui","window","sprite","color","panel","backlite","bright","dim","lcd","lvds","timing","porch","vblank","frame"]
import collections
for k in kws:
    hits=[(a,s) for a,s in strs if k in s.lower()]
    print("%-10s %4d"%(k,len(hits)))
print()
for k in ["dpu","screen","canvas","vram","framebuf","hsync","vsync","dotclk","b2y","stride","pclk","bias","timing","vblank","porch"]:
    hits=[(a,s) for a,s in strs if k in s.lower()]
    print("--- %s ---"%k)
    for a,s in hits[:12]:
        print("   %08X %r"%(a,s[:110]))
