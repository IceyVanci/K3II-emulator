import sys, struct
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(a,n,tag):
    print("=== %s @0x%08X ===" % (tag,a))
    for i in md.disasm(IMG[a-BASE:a-BASE+n], a):
        m=" <<<" if i.address==0x027128BC else ""
        print("%08X: %-8s %s%s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str,m))
def w(a):
    o=a-BASE
    return struct.unpack("<I", IMG[o:o+4])[0] if 0<=o<=len(IMG)-4 else None
s=None; a=0x027128BC
for _ in range(0x400):
    v=w(a)
    if v is not None and (v & 0xFFFF0000)==0xE92D0000 and (v & 0x4000): s=a; break
    a-=4
print("enclosing function start: 0x%08X" % s if s else "not found")
dis(0x02712880,0x60,"drawing routine around 0x027128BC")
