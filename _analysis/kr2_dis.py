
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dump(lo,hi,path):
    out=[]
    for i in md.disasm(bytes(IMG[lo-BASE:hi-BASE]),lo):
        out.append("0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
    open(path,"w",encoding="utf-8").write("\n".join(out)+"\n")
    print("%s: %d ins"%(path,len(out)))
dump(0x02518400,0x02519100,"_analysis/kr_rx.txt")
dump(0x026CA400,0x026CAC40,"_analysis/kr_uart.txt")
