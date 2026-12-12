import sys,os,struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
IMG=os.path.join(HERE,"p0_image.bin"); BASE=0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
data=open(IMG,"rb").read()
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dis(start,n):
    off=start-BASE
    for i in md.disasm(data[off:off+n*4], start):
        print("  0x%08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
print("=== draw_string 0x0282AC54 开头 48 条 ===")
dis(0x0282AC54,48)
