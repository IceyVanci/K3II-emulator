
import sys
sys.path.insert(0,r"_analysis")
from p6_lib import *
tg=[0x266B5BC,0x26703CC,0x2672CE0,0x266A4D0]
wd={t:[] for t in tg}
for a in range(BASE,END-4,4):
    v=u32(a)
    if v in wd: wd[v].append(a)
for t in tg:
    print("%08X pointer words: %s"%(t,["%08X"%x for x in wd[t][:8]]))
print()
print("=== 0x266B5BC head ===")
show(0x266B5BC,0x40)
