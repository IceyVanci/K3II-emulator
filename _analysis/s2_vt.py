# -*- coding: utf-8 -*-
import sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
N=len(IMG)//4; words=struct.unpack("<%dI"%N, IMG[:N*4])
def find(v):
    return [i*4+BASE for i,w in enumerate(words) if w==v]
TARGETS=[0x0212A7DC,0x0212A70C,0x0212A8DC,0x0212A950,0x0212A9C8,0x0212AB44,0x0212AB5C,0x0212ABE0]
print("===== 这些地址在镜像里的出现位置（= 函数指针表/虚表）=====")
for t in TARGETS:
    h=find(t)
    print("  0x%08X 出现 %d 次: %s"%(t,len(h),[hex(x) for x in h[:10]]))
print("\n===== 以 0x0212A7DC 所在表为中心 dump =====")
for t in (0x0212A7DC,0x0212A9C8):
    for h in find(t)[:3]:
        print("\n  --- 表项 0x%08X ---"%h)
        base=h-0x40
        for row in range(0,0xA0,0x10):
            a=base+row
            idx=(a-BASE)//4
            ws=[words[idx+k] if 0<=idx+k<N else 0 for k in range(0,4)]
            mark=" <<<" if a<=h<a+0x10 else ""
            print("    %08X  %s%s"%(a," ".join("%08X"%w for w in ws),mark))
