
# -*- coding: utf-8 -*-
"""m20_4svc —— 看那 4 个活着的服务（#8/#9/#17/#40）的处理函数在干什么。"""
import os, sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)
from capstone import *
IMG=open(os.path.join(HERE,"p0_image.bin"),"rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def show(a, n=0x40, label=""):
    print("--- %s 0x%08X" % (label, a))
    cnt=0
    for i in md.disasm(bytes(IMG[a-BASE:a+n-BASE]), a):
        print("    0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str)); cnt+=1
        if cnt>=14: break
SVC={8:("0x0214015C","0x021456A0","0x02145834","0x021458B4"),
     9:("0x0214146C",),
     17:("0x0213B1A8",),
     40:("0x02143704","0x02143788","0x02143874")}
for idx,hs in SVC.items():
    print("=== 服务 #%d ===" % idx)
    for h in hs:
        show(int(h,16), label="handler")
    print()
