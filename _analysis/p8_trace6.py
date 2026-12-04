import sys, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A
img = open("_analysis/p0_image.bin","rb").read()
# literal search for report_notify pointer
for v in (0x0261604C, 0x022EC348):
    pat = struct.pack("<I", v); i=-1; hs=[]
    while True:
        i = img.find(pat, i+1)
        if i<0: break
        hs.append(0x02000000+i)
    print("literal %08X: %d  %s" % (v, len(hs), ["0x%08X"%x for x in hs[:8]]))
print()
cpu = Cpu(img, mode="discovery", with_devices=True)
cpu.timer_enable = True
cpu.timer_irq = 27
g = lambda n: cpu.mu.reg_read(getattr(A, "UC_ARM_REG_"+n))
RD = lambda a, n=4: int.from_bytes(bytes(cpu.mu.mem_read(a, n)), "little")
ev=[]
def on_code(uc, addr, size, user):
    ev.append((cpu.ins, addr, g("R0"), g("R1"), g("R2"), g("R3"), g("LR"), g("SP")))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code, begin=0x0261604C, end=0x0261604C)
st = cpu.run(max_ins=3000000)
print("ins=%d stop=%s" % (st["instructions"], st["stop_reason"]))
for e in ev:
    print("entry ins=%-8d @%08X r0=%08X r1=%08X r2=%08X r3=%08X lr=%08X sp=%08X" % e)
print("total", len(ev))
if ev:
    sa = ev[0][3]
    print()
    print("=== save area r1=0x%08X, +0x120..0x1c0 ===" % sa)
    for off in range(0x120, 0x1c0, 4):
        a = sa + off
        print("  +0x%03X  %08X = %08X" % (off, a, RD(a)))
