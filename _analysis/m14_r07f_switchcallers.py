
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for TARGET in (0x0213EE24, 0x0213EE98):
    callers=[]
    for a in range(0x02000000, 0x02000000+N-4, 4):
        w=struct.unpack_from("<I", IMG, a-BASE)[0]
        if (w & 0xFF000000)==0xEB000000:
            imm=w & 0xFFFFFF
            if imm & 0x800000: imm-=0x1000000
            if a+8+imm*4 == TARGET: callers.append(a)
    print("bl -> 0x%08X ：%d 个调用者  %s" % (TARGET, len(callers), " ".join("0x%08X"%c for c in callers)))
print()
print("=== 第一个调用者的上下文（前 16 条）===")
T=0x0213EE24
first=None
for a in range(0x02000000, 0x02000000+N-4, 4):
    w=struct.unpack_from("<I", IMG, a-BASE)[0]
    if (w & 0xFF000000)==0xEB000000:
        imm=w & 0xFFFFFF
        if imm & 0x800000: imm-=0x1000000
        if a+8+imm*4 == T: first=a; break
if first:
    for i in md.disasm(bytes(IMG[first-0x40-BASE:first-BASE+4]), first-0x40):
        print("  0x%08X  %-8s %s%s" % (i.address,i.mnemonic,i.op_str,"   <<< bl 切换函数" if i.address==first else ""))
