
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM); word=lambda a: struct.unpack_from("<I",IMG,a-BASE)[0]
for target in (0x02135784, 0x02134C04, 0x0213C28C):
    st=None
    for k in range(0,0x300,4):
        if (word(target-k) & 0xFFFF4000)==0xE92D4000: st=target-k; break
    print("写入点 0x%08X 所属函数起点 %s" % (target, ("0x%08X"%st) if st else "未找到"))
    lo=st if st else target-0x40
    n=0
    for i in md.disasm(bytes(IMG[lo-BASE:target+4-BASE]), lo):
        print("   0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str)); n+=1
        if n>26: print("   …"); break
    print()
