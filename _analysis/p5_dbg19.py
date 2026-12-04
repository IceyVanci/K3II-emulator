import json
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start,n):
    return "\n".join("  %08X  %-8s %-8s %s" % (i.address,i.bytes.hex(),i.mnemonic,i.op_str) for i in md.disasm(img[start-BASE:start-BASE+n*4], start))
bl=json.load(open("_analysis/p5_bl.json"))
BIT=open("_analysis/p5_bitmap.bin","rb").read()
def ex(a):
    i=(a-BASE)>>2
    return bool(BIT[i>>3]&(1<<(i&7))) if 0<=i<len(BIT)*8 else False
tgt=set(t for a,t in bl)
ins=[t for t in tgt if 0x02753000<=t<0x02760000]
print("BL-target functions in 0x02753000..0x02760000: %d, executed: %d" % (len(ins), sum(1 for t in ins if ex(t))))
exl=[t for t in sorted(ins) if ex(t)]
print("executed entries:", " ".join("%08X"%t for t in exl[:30]))
print()
print("=== 0x02753534 (largest executed run start) ===")
print(dis(0x02753534, 18))
print()
print("=== 0x02754144 ===")
print(dis(0x02754144, 18))
