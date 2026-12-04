# -*- coding: utf-8 -*-
"""S-7：A9 读第二核邮箱应答字 0xC0001F50 时，在等什么值？"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP
from k3ii.engine.cpu import Cpu
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
cpu = Cpu(data, mode="strict", with_devices=True); cpu.timer_enable = True
recs = []
def on_r(u, access, address, size, value, user):
    if 0xC0001F40 <= address < 0xC0001F60 and len(recs) < 30:
        recs.append((cpu.ins, cpu.timer_ticks, address, u.reg_read(UC_ARM_REG_PC),
                     u.reg_read(UC_ARM_REG_LR), u.reg_read(UC_ARM_REG_SP)))
cpu.mu.hook_add(UC_HOOK_MEM_READ, on_r)
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=4_000_000)
print("跑到 ins=%d，抓到 %d 次邮箱读" % (cpu.ins, len(recs)))
for ins, t, addr, pc, lr, sp in recs[:20]:
    print("   ins=%-10d t=%-4d 读 0x%08X  pc=0x%08X lr=0x%08X sp=0x%08X" % (ins, t, addr, pc, lr, sp))
pcs = sorted({r[3] for r in recs})
print("涉及的读指令 PC: %s" % ["0x%08X" % p for p in pcs])
print()
for pc0 in pcs[:4]:
    lo = pc0 - 0x28
    print("== 0x%08X 附近 ==" % lo)
    off = lo - 0x02000000
    for ins in md.disasm(data[off:off+0x70], lo):
        mark = "  <<< 读" if ins.address == pc0 else ""
        print("   0x%08X  %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
    print()
