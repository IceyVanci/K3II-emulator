
import re,sys
sys.path.insert(0,r"_analysis")
from p6_lib import *
pats=[b"\\[LVS\\]",b"CDpu",b"DPU",b"Vram",b"VRAM",b"IO_B2Y",b"B2Y",b"Dpu",b"CLKSTOP"]
strs=[(m.start()+BASE, m.group().decode('latin1')) for m in re.finditer(rb"[\x20-\x7e]{4,}", IMG)]
for p in pats:
    rx=re.compile(p)
    hits=[(a,s) for a,s in strs if rx.search(s.encode('latin1'))]
    print("=== %s : %d ==="%(p.decode(),len(hits)))
    for a,s in hits[:40]:
        print("   %08X %r"%(a,s[:120]))
