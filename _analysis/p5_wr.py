import sys, collections
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
cpu=Cpu(img,mode="discovery",with_devices=True)
st=cpu.run(max_ins=4000000)
w=[(pc,ad,v) for pc,ad,v,sz in cpu.router.log]
blk=collections.Counter("%08X"%(ad & 0xFFFFF000) for pc,ad,v in w)
print("device writes:", len(w))
print("writes by 4K block (0x3/0xD only):")
for k,v in sorted(blk.items()):
    if k.startswith("3") or k.startswith("D"): print("   %s x%d" % (k,v))
print()
print("any write to 0x3001..0x3003? ", [x for x in blk if 0x30010000<=int(x,16)<0x30040000])
