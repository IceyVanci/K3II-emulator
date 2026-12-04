
import sys
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import *
from capstone import *
from k3ii.engine.cpu import Cpu
img=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def dis(a,n,tag):
    print("=== %s @%08X ===" % (tag,a))
    for i in md.disasm(img[a-BASE:a-BASE+n], a):
        print("  %08X  %-8s %s" % (i.address,i.mnemonic,i.op_str))
dis(0x0213A488,0x60,"0x0213A4D8 前后")
c=Cpu(img,mode="strict",with_devices=True); c.timer_enable=True
hits={}
def on(uc,a,s,u):
    hits[a]=hits.get(a,0)+1
h=c.mu.hook_add(unicorn.UC_HOOK_CODE,on,begin=0x0213A4DC,end=0x0213A4DC)
c.run(max_ins=2_000_000)
c.mu.hook_del(h)
print()
print("0x0213A4DC（真正的函数体）在 200 万条内被执行: %d 次" % hits.get(0x0213A4DC,0))
