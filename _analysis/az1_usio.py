import sys, collections
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
BASE=0x30080000
c.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE,lambda u,a,ad,s,v,us: writes.append((c.ins,u.reg_read(UC_ARM_REG_PC),ad-BASE,v,s)),begin=BASE,end=BASE+0xFFF)
writes=[]
c.mu.hook_add(unicorn.UC_HOOK_MEM_READ,lambda u,a,ad,s,v,us: reads.append((c.ins,u.reg_read(UC_ARM_REG_PC),ad-BASE,s)),begin=BASE,end=BASE+0xFFF)
reads=[]
c.run(max_ins=1_140_000_000)
print("usio writes: %d, reads: %d" % (len(writes),len(reads)))
wc=collections.Counter((w[2],w[4]) for w in writes)
print("write offsets (off,size): %s" % {"0x%X/%d"%k:v for k,v in wc.most_common(10)})
rc=collections.Counter((r[2],r[3]) for r in reads)
print("read offsets (off,size): %s" % {"0x%X/%d"%k:v for k,v in rc.most_common(10)})
print("first 25 writes:")
for ins,pc,off,v,s in writes[:25]: print("   ins=%-12d pc=0x%08X off=0x%X val=0x%X size=%d" % (ins,pc,off,v,s))
print("first 15 reads:")
for ins,pc,off,s in reads[:15]: print("   ins=%-12d pc=0x%08X off=0x%X size=%d" % (ins,pc,off,s))
