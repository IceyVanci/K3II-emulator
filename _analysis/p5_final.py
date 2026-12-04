import sys, collections, json
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
cpu=Cpu(img,mode="discovery",with_devices=True)
st=cpu.run(max_ins=4000000)
rd=cpu.router.reads
def dump(lo,hi,label):
    sel=sorted((a,c) for a,c in rd.items() if lo<=a<hi)
    print("=== %s: %d distinct, %d reads ===" % (label,len(sel),sum(c for a,c in sel)))
    for a,c in sel: print("   %08X x%d" % (a,c))
dump(0x30000000,0x40000000,"0x3xxxxxxx reads during boot")
dump(0xD0000000,0xE0000000,"0xDxxxxxxx reads during boot")
# also: writes to those ranges from router.log
wl=[(pc,ad,v) for pc,ad,v,sz in cpu.router.log if 0x30000000<=ad<0x40000000 or 0xD0000000<=ad<0xE0000000]
print("\n=== MMIO writes in 0x3xxx/0xDxxx (from device write log, n=%d) ===" % len(wl))
for pc,ad,v in wl[:80]: print("   pc=%08X addr=%08X val=%08X" % (pc,ad,v))
