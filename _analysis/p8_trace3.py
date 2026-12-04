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

SITES = {0x02616144:"disp_load_ip", 0x02616150:"disp_blx", 0x022EC348:"dispatcher",
         0x022EC374:"br_dataabort", 0x022EC384:"br_undef", 0x022EC394:"br_prefetch"}
REGS = ("R0","R1","R2","R3","R4","R5","R6","R7","R8","FP","IP","LR","SP")
ev = []
def on_code(uc, addr, size, user):
    tag = SITES[addr]
    rec = {"ins": cpu.ins, "tag": tag, "site": addr}
    for r in REGS:
        rec[r] = g(r)
    rec["[r5+0x10]"] = RD((g("R5") + 0x10) & 0xFFFFFFFF)
    ev.append(rec)
for a in SITES:
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code, begin=a, end=a)
st = cpu.run(max_ins=3000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
for rec in ev:
    print("ins=%-8d %-14s @%08X r0=%08X r1=%08X r2=%08X r3=%08X r4=%08X r5=%08X r6=%08X r7=%08X fp=%08X ip=%08X lr=%08X sp=%08X [r5+0x10]=%08X" %
          (rec["ins"], rec["tag"], rec["site"], rec["R0"], rec["R1"], rec["R2"], rec["R3"],
           rec["R4"], rec["R5"], rec["R6"], rec["R7"], rec["FP"], rec["IP"], rec["LR"], rec["SP"],
           rec["[r5+0x10]"]))
print("total", len(ev))
