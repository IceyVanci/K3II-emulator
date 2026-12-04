import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
g = lambda n: cpu.mu.reg_read(getattr(A, "UC_ARM_REG_"+n))
RD = lambda a, n=4: int.from_bytes(bytes(cpu.mu.mem_read(a, n)), "little")
ev=[]
def on(uc, addr, size, user):
    r0, r5 = g("R0"), g("R5")
    ev.append((cpu.ins, addr, r5, r0, RD(r0+8), RD(r0+0x14), RD(r0+0x18), g("R2")))
def on_store(uc, addr, size, user):
    ev.append((cpu.ins, addr, g("R4"), g("R2"), 0, 0, 0, g("R2")))
# after ldr r0,[r5,#0x1b4] ; and the two stores
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on, begin=0x022F1E64, end=0x022F1E64)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_store, begin=0x022F1F00, end=0x022F1F00)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_store, begin=0x022F1F74, end=0x022F1F74)
st = cpu.run(max_ins=3000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
print("console=%r" % st["console"][:140])
print()
print("(ins, site, r5/r4, r0/r2, [r0+8], [r0+0x14], [r0+0x18], r2)")
for e in ev[:12]:
    print("  ins=%-8d @%08X  a=%08X b=%08X c=%08X d=%08X e=%08X f=%08X" % e)
print()
print("=== record 0x404B084C .. 0x404B08E0 (after run) ===")
for a in range(0x404B084C, 0x404B08E4, 4):
    print("  0x%08X = %08X  (rec+0x%02X)" % (a, RD(a), a-0x404B084C))
