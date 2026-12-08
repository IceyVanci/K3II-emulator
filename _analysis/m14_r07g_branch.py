
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read(); BASE=0x02000000; N=len(IMG)
for TARGET in (0x0213EE24,):
    b_t=[]; lit=[]
    for a in range(0x02000000, 0x02000000+N-4, 4):
        w=struct.unpack_from("<I", IMG, a-BASE)[0]
        if (w & 0xFF000000)==0xEA000000:          # b #imm
            imm=w & 0xFFFFFF
            if imm & 0x800000: imm-=0x1000000
            if a+8+imm*4==TARGET: b_t.append(a)
        if w==TARGET: lit.append(a)
    print("b  -> 0x%08X ：%d  %s" % (TARGET, len(b_t), " ".join("0x%08X"%x for x in b_t[:10])))
    print("字面量 == 0x%08X ：%d  %s" % (TARGET, len(lit), " ".join("0x%08X"%x for x in lit[:10])))
