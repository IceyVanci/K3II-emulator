
import sys
sys.path.insert(0,".")
from capstone import *
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for w in (0xE4910000, 0xE4810000, 0xE4911000, 0xE4811000):
    ins=list(md.disasm(w.to_bytes(4,"little"),0))
    print("%08X -> %s" % (w, (ins[0].mnemonic+" "+ins[0].op_str) if ins else "??"))
