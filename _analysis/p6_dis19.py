
import sys
sys.path.insert(0,r"_analysis")
from p6_lib2 import *
seq=walk(0x26C2B6C,0x26C3100)
print("instrs:",len(seq))
for ad,mn,ops in seq:
    if mn in ("ldr","str","ldrd","strd","ldrb","strb","ldrh","strh","movw","movt","bl","blx","or","and","bfi","ubfx","orr","bic","cmp"):
        print("%08X: %-6s %s"%(ad,mn,ops))
