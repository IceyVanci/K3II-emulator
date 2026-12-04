
import sys
sys.path.insert(0,r"_analysis")
from p6_lib import *
for name_addr in (0x20D96AC,0x20D1798,0x20D97FA):
    hits=[a for a in range(BASE,END-4,4) if u32(a)==name_addr]
    print("name %08X refs: %s"%(name_addr,["%08X"%a for a in hits]))
    for h in hits[:2]:
        print("   context around %08X:"%h)
        for a in range(h-0x14,h+0x8,4):
            v=u32(a)
            tag=""
            if 0x2000000<=v<0x11000000: tag=" <-code?"
            print("     %08X: %08X%s"%(a,v,tag))
