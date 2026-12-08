
# -*- coding: utf-8 -*-
"""m14_r07i —— 谁把「函数指针表 0x02153AA8」算出来？（找不到字面量，就找 PC 相对加法）"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
LO, HI = 0x02153A80, 0x02153AE0
hits=[]
for a in range(0x02000000, 0x02000000+N-4, 4):
    w=struct.unpack_from("<I", IMG, a-BASE)[0]
    # add rd, pc, #imm  (ARM: cond 0010100 S Rn Rd imm12, Rn=15)
    if (w & 0x0FFF0000)==0x028F0000:
        rd=(w>>12)&0xF; imm=w & 0xFFF
        tgt=a+8+imm
        if LO<=tgt<HI:
            hits.append((a,rd,tgt))
print("add rX,pc,#imm 落到表区 [0x%08X,0x%08X) 的站点：%d" % (LO,HI,len(hits)))
for a,rd,t in hits[:12]:
    print("   0x%08X  add r%d, pc, #0x%X -> 0x%08X" % (a,rd,t-(a+8),t))
# 也看看「先取表基址附近常量、再 +0x10」的模式：找字面量落在表附近 ±0x100 的
print()
near=[]
for a in range(0x02000000, 0x02000000+N-4, 4):
    w=struct.unpack_from("<I", IMG, a-BASE)[0]
    if 0x02153000 <= w < 0x02154000:
        near.append((a,w))
print("字面量落在 0x02153xxx 的共 %d 个；其中与表相差 < 0x200 的：" % len(near))
for a,w in near:
    if abs(w-0x02153AA8) < 0x200:
        print("   0x%08X = 0x%08X（差 0x%X）" % (a,w,w-0x02153AA8))
