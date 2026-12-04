
import sys, collections, struct
sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu
import unicorn
from unicorn import arm_const as A

img = open("_analysis/p0_image.bin","rb").read()
cpu = Cpu(img, mode="strict", with_devices=True)

by_lr = collections.defaultdict(collections.Counter)
by_code = collections.defaultdict(set)
hits = []

def h(uc, addr, size, user):
    r0 = uc.reg_read(A.UC_ARM_REG_R0); r1 = uc.reg_read(A.UC_ARM_REG_R1)
    r2 = uc.reg_read(A.UC_ARM_REG_R2); r3 = uc.reg_read(A.UC_ARM_REG_R3)
    lr = uc.reg_read(A.UC_ARM_REG_LR)
    by_lr[lr][r1] += 1
    by_code[r1].add(lr)
    if len(hits) < 5 or r1 == 0x804D0400:
        hits.append((cpu.ins, r0, r1, r2, r3, lr))

cpu.mu.hook_add(unicorn.UC_HOOK_CODE, h, begin=0x02544CB8, end=0x02544CB8)
st = cpu.run(max_ins=714500)
print("stopped:", st["instructions"], st["pc"], st["stop_reason"], "console=", repr(st["console"][:80]))
print("\n== call sites (lr) ==  count, r1 values")
for lr, c in sorted(by_lr.items(), key=lambda kv: -sum(kv[1].values())):
    tot = sum(c.values())
    print("  lr=%08X  n=%4d  r1: %s" % (lr, tot, ", ".join("%08X x%d"%(v,n) for v,n in c.most_common(4))))
print("\n== per code: call sites ==")
for code, sites in sorted(by_code.items(), key=lambda kv: -len(kv[1])):
    print("  code %08X  sites %s" % (code, " ".join("%08X"%s for s in sorted(sites))))
print("\nfirst hits:", hits[:5])
