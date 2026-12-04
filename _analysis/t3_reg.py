
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()
c = Cpu(img, mode="strict", with_devices=True)
c.timer_enable = True
rec = collections.Counter()
samples = []
def rd(uc, a):
    try: return int.from_bytes(uc.mem_read(a, 4), "little")
    except Exception: return None
def on_code(uc, address, size, user):
    if address == 0x0256FCA0:
        r0 = uc.reg_read(UC_ARM_REG_R0)
        # 此时 r0 已经是 [reg] 的值？不，这里 r0 是 +0x2C 的读取结果所在寄存器前的地址
        rec[("pc", r0)] += 1
        if len(samples) < 5:
            samples.append((c.ins, hex(r0 or 0)))
c.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)
s = c.run(max_ins=25_000_000)
print("ins=%d stop=%s console=%d" % (s["instructions"], s["stop_reason"], s["console_chars"]))
print("at 0x0256FCA0 r0 values:", [(k[1], v) for k, v in rec.most_common(4)])
print("samples:", samples)
