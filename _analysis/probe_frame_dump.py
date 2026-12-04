
import sys
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
rec = []
state = {"entry_sp": None}
def entry(uc, addr, size, user):
    if state["entry_sp"] is None:
        state["entry_sp"] = uc.reg_read(A.UC_ARM_REG_SP)
        rec.append(("entry_sp", state["entry_sp"]))
def stub(uc, addr, size, user):
    sp = uc.reg_read(A.UC_ARM_REG_SP)
    words = []
    for i in range(6):
        try: words.append(int.from_bytes(bytes(uc.mem_read(sp + i*4, 4)), "little"))
        except Exception: words.append(-1)
    rec.append(("at-0x022EC2DC sp=0x%08X" % sp, words))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, entry, begin=0x02000044, end=0x02000044)
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, stub, begin=0x022EC2DC, end=0x022EC2DC)
st = cpu.run(max_ins=1200000)
print("ins=%d stop=%s ticks=%d taken=%d" % (st["instructions"], st["stop_reason"], st["timer_ticks"], st["irq"]["taken"]))
for tag, v in rec:
    if isinstance(v, list):
        print("  %s" % tag)
        for i, w in enumerate(v):
            mark = " <-- 将作为 PC" if i == 4 else ""
            print("     [sp+%d] = %08X%s" % (i*4, w & 0xFFFFFFFF, mark))
    else:
        print("  %s = 0x%08X" % (tag, v))
