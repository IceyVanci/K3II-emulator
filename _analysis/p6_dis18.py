
import sys
sys.path.insert(0,r"_analysis")
from p6_lib import *
ins=list(dis(0x26C27B8,0x120))
print("n instr:",len(ins))
show(0x26C27B8,0xD0)
