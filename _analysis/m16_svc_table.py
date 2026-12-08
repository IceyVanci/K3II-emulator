
# -*- coding: utf-8 -*-
"""m16_svc_table —— 解析 syscall 分派表：0x022EC2A8 处 [literal] -> [ptr] -> table[svc]. """
import os, sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from capstone import *

IMG=open(os.path.join(HERE,"p0_image.bin"),"rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def iw(a): return struct.unpack_from("<I", IMG, a-BASE)[0]

LIT=0x022EC314
print("字面量槽 0x%08X 在镜像里的值 = 0x%08X" % (LIT, iw(LIT)))
cpu,_=profiles.build("P-resume"); mu=cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),"little")
    except Exception: return None
gl=iw(LIT)
print("运行时 [0x%08X] = 0x%08X（表基址指针所在的全局）" % (gl, u32(gl) or 0))
tbl=u32(gl)
print("表基址 = 0x%08X" % (tbl or 0))
if tbl:
    print("表中前 0x20 项（svc 号 -> 处理函数）：")
    for k in range(0x20):
        v=u32(tbl+k*4)
        if v:
            print("   svc #%-3d -> 0x%08X" % (k, v))
    h6=u32(tbl+6*4)
    print()
    print("svc #6 处理函数 = 0x%08X" % (h6 or 0))
    if h6 and 0x02000000 <= h6 < 0x03000000:
        print("  前 24 条：")
        for i in md.disasm(bytes(IMG[h6-BASE:h6+0x60-BASE]), h6):
            print("     0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
