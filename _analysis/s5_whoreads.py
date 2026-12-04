# -*- coding: utf-8 -*-
"""S-5：是谁在读按键寄存器 0xD0002054？—— 抓 PC/LR/SP。"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP
from k3ii.engine import snapshot as S
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
data = open(IMG, "rb").read()
cpu, _ = S.restore(data, S.read(SNAP), mode="strict", with_devices=True)
mu = cpu.mu
TB, ST = 0x409F8008, 0xF0
cpu.timer_enable = True
recs = []
def on_r(u, access, address, size, value, user):
    if address != 0xD0002054: return
    if len(recs) < 12:
        recs.append((cpu.ins, u.reg_read(UC_ARM_REG_PC), u.reg_read(UC_ARM_REG_LR),
                     u.reg_read(UC_ARM_REG_SP)))
h = mu.hook_add(UC_HOOK_MEM_READ, on_r)
t0 = cpu.ins
cpu._stop_reason = ""
cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=t0 + 2_000_000)
mu.hook_del(h)
print("抓到 %d 次读 0xD0002054" % len(recs))
for ins, pc, lr, sp in recs:
    owner = ""
    if 0x7EA00000 <= sp < 0x7EB00000:
        for s in range(96):
            t = TB + s*ST
            try: e = int.from_bytes(bytes(mu.mem_read(t+0xE0,4)), "little")
            except Exception: break
            if abs(e - sp) < 0x8000: owner = "（任务槽%d 的栈）" % s; break
    print("   ins=%-12d pc=0x%08X lr=0x%08X sp=0x%08X%s" % (ins, pc, lr, sp, owner))
print()
if recs:
    pc0 = recs[0][1]
    lo = pc0 - 0x20
    print("读指令附近 0x%08X 起：" % lo)
    try:
        buf = bytes(mu.mem_read(lo, 0x50))
        for ins in md.disasm(buf, lo):
            mark = "  <<< 读" if ins.address == pc0 else ""
            print("   0x%08X  %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
    except Exception as e:
        print("   读不到: %s" % e)
