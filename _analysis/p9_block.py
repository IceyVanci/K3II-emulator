
import sys
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin", "rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)

CB = 0x409F6820
def rd(a):
    try: return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
    except Exception: return -1

svc_log = []
orig_enter = cpu.exc.enter
def wrap(*a, **k):
    kind = a[0] if a else k.get("kind")
    if kind == "svc":
        svc_log.append((cpu.ins,
                        cpu.mu.reg_read(UC_ARM_REG_LR),
                        cpu.mu.reg_read(UC_ARM_REG_R7),
                        cpu.mu.reg_read(UC_ARM_REG_R0),
                        cpu.mu.reg_read(UC_ARM_REG_R1),
                        cpu.mu.reg_read(UC_ARM_REG_R2)))
    return orig_enter(*a, **k)
cpu.exc.enter = wrap

trans = []
prev = None
def on_code(uc, address, size, user):
    if cpu.ins % 2000 == 0 and cpu.ins > 3400000:
        cur = rd(CB); rdy = rd(CB + 4)
        if (cur, rdy) != prev:
            trans.append((cpu.ins, cur, rdy))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)

st = cpu.run(max_ins=4000000)
print("STOP", st["stop_reason"], "ins", st["instructions"])
print("transitions of (cur,ready) after 3.4M:")
for t in trans[-16:]:
    print("   ins=%-9d cur=0x%08X ready=0x%08X" % t)

# 找出 cur 变 0 的那一次
zero_at = None
for i, (ins, cur, rdy) in enumerate(trans):
    if cur == 0 and i > 0:
        zero_at = ins
        break
print("cur goes 0 at approx ins =", zero_at)

print()
print("SVC right before that (last 25 with ins <= %s):" % (zero_at or 0))
sel = [r for r in svc_log if zero_at is None or r[0] <= zero_at][-25:]
for r in sel:
    print("   ins=%-9d lr=0x%08X r7=0x%08X r0=0x%08X r1=0x%08X r2=0x%08X" % r)
print("total svc observed:", len(svc_log))
