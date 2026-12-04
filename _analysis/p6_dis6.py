
import sys; sys.path.insert(0,r"_analysis")
from p6_lib import *
def dumpstr(a,n):
    off=a-BASE
    for i in range(0,n,16):
        chunk=IMG[off+i:off+i+16]
        print("%08X  %s  %s"%(a+i," ".join("%02X"%b for b in chunk),"".join(chr(b) if 32<=b<127 else "." for b in chunk)))
dumpstr(0x24C5340,0x90)
print()
show(0x24C53C0,0x140)
