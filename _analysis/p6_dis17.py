
import sys,re
sys.path.insert(0,r"_analysis")
from p6_lib import *
cnt=0
for ad,by,mn,ops,i in dis(0x26C27B8,0x3B0):
    if mn in ("ldr","str","ldrd","strd","ldrb","strb","ldrh","strh","movw","movt","bl"):
        print("%08X: %-6s %s"%(ad,mn,ops))
        cnt+=1
print("total ops:",cnt)
