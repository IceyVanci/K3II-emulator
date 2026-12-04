import sys
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
print("=== EMTsk spin 0x02120B80..0x02120CB0 ===")
for i in md.disasm(IMG[0x02120B80-BASE:0x02120B80-BASE+0x130], 0x02120B80):
    m=" <<<" if 0x02120BFC<=i.address<=0x02120C10 else ""
    m2=" <== literal 0x40308020" if i.address==0x02120C9C else ""
    print("%08X: %-8s %s%s%s"%(i.address," ".join("%02X"%b for b in i.bytes), i.mnemonic+" "+i.op_str,m,m2))
