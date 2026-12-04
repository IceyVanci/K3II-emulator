
import sys; sys.path.insert(0,r"_analysis")
from p6_lib import *
print("=== push-lr candidates before 0x2405EBC ===")
c=find_func_start(0x2405EBC, 0x3000)
for a,w in c[-10:]: print("  %08X %08X"%(a,w))
print()
print("=== disasm 0x2405E00..0x2405F60 ===")
show(0x2405E00,0x160)
