
import sys,re
sys.path.insert(0,r"_analysis")
from p6_lib import *
def ror(v,r):
    r%=32
    return ((v>>r)|(v<<(32-r)))&0xFFFFFFFF if r else v
# find adr site for the STORE dump banner
def adr_sites(target):
    s=[]
    for a in range(BASE+0x300, END-4, 4):
        w=u32(a)
        if (w & 0x0FFF0000)==0x028F0000:
            if (a+8+ror(w&0xFF,((w>>8)&0xF)*2))&0xFFFFFFFF==target: s.append(a)
    return s
site=adr_sites(0x26E1919)
print("banner adr site:",["%08X"%x for x in site])
a=site[0]
fs=find_func_start(a,0x4000)
start=fs[-1][0]
print("func start ~ %08X"%start)
show(start,0x80)
