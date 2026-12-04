
import sys
sys.path.insert(0,".")
from capstone import *
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for w in (0xEE1D0F90, 0xEE0D0F90, 0xEE1D4F90, 0xEE1D5F70):
    b=w.to_bytes(4,"little")
    print("%08X -> %s" % (w, "; ".join(i.mnemonic+" "+i.op_str for i in md.disasm(b, 0))))
