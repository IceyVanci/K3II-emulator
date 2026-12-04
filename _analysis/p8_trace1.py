import sys, collections
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()

WRAP = {0x0273D09C:"Undef", 0x0273D0BC:"Prefetch", 0x0273D0DC:"DataAbort"}
ACK  = 0x0273D024
PRINTF = 0x027073EC

cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
g = lambda n: cpu.mu.reg_read(getattr(A, "UC_ARM_REG_"+n))

events = []
def on_code(uc, addr, size, user):
    if addr in WRAP or addr == ACK:
        events.append((cpu.ins, addr, g("R0"), g("R1"), g("R2"), g("R3"), g("LR"), g("SP")))
        if addr == ACK:
            try: v = int.from_bytes(bytes(uc.mem_read(0x0273D120, 8)), "little")
            except Exception: v = -1
for a in list(WRAP) + [ACK]:
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code, begin=a, end=a)

mem = []
def on_read(uc, access, address, size, value, user):
    mem.append((cpu.ins, address, size, value, g("PC"), g("LR")))
for lo, hi in ((0x30012000, 0x30013000), (0xD0002000, 0xD0003000)):
    cpu.mu.hook_add(unicorn.UC_HOOK_MEM_READ, on_read, begin=lo, end=hi-1)

st = cpu.run(max_ins=3000000)
print("ins=%d stop=%s console=%d" % (st["instructions"], st["stop_reason"], st["console_chars"]))
print("console=%r" % st["console"][:160])
print()
print("=== wrapper/ack hits (ins, addr, r0, r1, r2, r3, lr, sp) ===")
for e in events[:40]:
    print("  ins=%-8d %08X r0=%08X r1=%08X r2=%08X r3=%08X lr=%08X sp=%08X" % e)
print("  total", len(events))
print()
print("=== DSP-status region reads: (ins, addr, size, value, pc, lr) ===")
c = collections.Counter((a, s, v) for _, a, s, v, _, _ in mem)
for (a, s, v), n in sorted(c.items())[:40]:
    print("  addr=%08X size=%d val=%08X n=%d" % (a, s, v & 0xFFFFFFFF, n))
print("  total reads", len(mem))
print("=== first 25 raw ===")
for r in mem[:25]:
    print("  ins=%-8d addr=%08X size=%d val=%08X pc=%08X" % r)
