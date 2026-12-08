
# -*- coding: utf-8 -*-
"""m14_r09g —— 0x027B162C / 0x027B1658 / 0x027DB344 / 0x027DB368 / 0x024C46DC 所在函数是什么。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def start_of(a, back=0x600):
    for k in range(0, back, 4):
        w=struct.unpack_from("<I", IMG, a-k-BASE)[0]
        if (w & 0xFFFF4000)==0xE92D4000:
            return a-k
    return None
SITES=[0x027B162C, 0x027B1658, 0x027DB344, 0x027DB368, 0x024C46DC]
for s in SITES:
    st=start_of(s)
    print("=== 调用点 0x%08X → 函数起点 %s ===" % (s, ("0x%08X"%st) if st else "未找到"))
    lo = st if st else s-0x60
    for i in md.disasm(bytes(IMG[lo-BASE:s+4-BASE]), lo):
        mark = "   <<< svc 包装调用" if i.address==s else ""
        print("   0x%08X  %-8s %s%s" % (i.address,i.mnemonic,i.op_str,mark))
    print()
