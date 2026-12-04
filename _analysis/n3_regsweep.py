
import sys
sys.path.insert(0,".")
from unicorn.arm_const import UC_ARM_REG_CPSR
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S
img=open("_analysis/p0_image.bin","rb").read()
SNAP=S.read("_checkpoints/boot.k3s")
EM=0x409F80F8
CASES=[(104,"blkc3000",0x004),(105,"blkc3000",0x80C),(106,"blkc3000",0x1110),(107,"blkc3000",0x1210),
       (143,"blk3002",0x14),(144,"blk3002",0x24),(148,"blk3002",0x64),
       (194,"blkd0010",0x34)]
VALUES=[0,1,2,0xFFFFFFFF]
print("%-4s %-10s %-6s %-10s %-12s %-8s %s" % ("irq","dev","off","value","ins delta","EMstate","stop"))
for irq,dev,off in CASES:
    base_delta=None
    for val in VALUES:
        c,_=S.restore(img, SNAP, mode="strict", with_devices=True)
        d=None
        for dd in c.router.devices:
            if dd.name==dev: d=dd; break
        if d is None: 
            print("找不到设备", dev); break
        d.set_word(off, val)
        i0=c.ins
        c.mu.reg_write(UC_ARM_REG_CPSR, c.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
        c.raise_irq(irq)
        for _ in range(3):
            c.resume(min(c.ins+300_000, 1_140_900_000))
            if c._stop_reason != "max-instructions": break
        em=c.mu.mem_read(EM+0x3B,1)[0]
        if base_delta is None: base_delta=c.ins-i0
        mark=" <<<" if (c.ins-i0)!=base_delta else ""
        print("%-4d %-10s 0x%-4X 0x%-10X %-12d %-8d %s%s" % (irq,dev,off,val,c.ins-i0,em,c._stop_reason,mark), flush=True)
