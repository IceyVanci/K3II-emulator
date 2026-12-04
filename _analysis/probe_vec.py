
import sys, struct
sys.path.insert(0, ".")
import unicorn
import unicorn.arm_const as A
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)
mu = cpu.mu
st = {}
def on_intr(uc, intno, user):
    mrc = getattr(uc, "ctl_get_cp15", None)
    # read SCTLR via a tiny MRC sequence is not directly exposed; use mem hook on the MCR instead
    uc.emu_stop()
mu.hook_add(unicorn.UC_HOOK_INTR, on_intr)

# capture SCTLR writes
sctlr = []
def on_write(uc, access, address, size, value, user):
    pass
cpu.run(entry=0x02000200, max_ins=200000)

print("image len %08X" % len(img))
print("--- 0x02000000 (image head) ---")
print(img[0:32].hex())
print("--- 0xFFFF0000 (shadow mpcore) ---")
for d in cpu.router.devices:
    if d.base == 0xFFFF0000:
        print("mpcore nonzero words:", [( "+0x%03X"%o, "0x%08X"%d.word(o)) for o in range(0,d.size,4) if d.word(o)][:20])
        nz = sum(1 for o in range(0,d.size,4) if d.word(o))
        print("nonzero count", nz, "accesses", d.accesses)
print("--- writes into 0xFFFF0000..+0x40 ---")
