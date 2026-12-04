
import sys
sys.path.insert(0,".")
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S

img=open("_analysis/p0_image.bin","rb").read()

def probe(with_save):
    c=Cpu(img,mode="strict",with_devices=True,track_pages=True)
    c.timer_enable=True
    c.run(max_ins=1_000_000)
    print("  after run: ins=%d pc=%08X stop=%r max_ins=%d pending=%d" % (
        c.ins, c.mu.reg_read(UC_ARM_REG_PC), c._stop_reason, c.max_ins, len(c.router.pending)))
    if with_save:
        s=S.save(c)
        print("  after save: ins=%d pc=%08X stop=%r pending=%d dirty=%d" % (
            c.ins, c.mu.reg_read(UC_ARM_REG_PC), c._stop_reason, len(c.router.pending), len(c.dirty_pages)))
    for k in range(1,6):
        c.resume(1_000_000+k)
        print("   k=%d ins=%d pc=%08X stop=%r" % (k, c.ins, c.mu.reg_read(UC_ARM_REG_PC), c._stop_reason))

print("=== 不调用 save ===")
probe(False)
print("=== 调用 save ===")
probe(True)
