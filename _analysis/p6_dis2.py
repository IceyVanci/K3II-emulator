
import sys; sys.path.insert(0,r"_analysis")
from p6_lib import *
c=find_func_start(0x24C6080, 0x3000)
print("push-lr candidates before 0x24C6080:")
for a,w in c[-12:]:
    print("  %08X %08X"%(a,w))
print()
print("=== dump 0x24C6400..0x24C6620 (strings) ===")
def dumpstr(a,n):
    off=a-BASE
    for i in range(0,n,16):
        chunk=IMG[off+i:off+i+16]
        print("%08X  %s  %s"%(a+i," ".join("%02X"%b for b in chunk),"".join(chr(b) if 32<=b<127 else "." for b in chunk)))
dumpstr(0x24C6400,0x220)
