# -*- coding: utf-8 -*-
"""C-9：第二核到底在 0xCB000000 段上做什么？—— 把访问点全记下来。

背景：C-7 实测，第二核跑到约 5.2 万条时第一次碰到未建模地址 0xCB000000（读）。
本脚本保留「按需补零页」，但把该段的所有读写连同 PC 记下来，形成一张寄存器访问图。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_UNMAPPED, UcError
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
WIN = (0xC0000000, 0xC0010000); DRAM = (0x40000000, 0x40C00000)
CB_LO, CB_HI = 0xCB000000, 0xCC000000
cpu = Cpu(data, mode="strict", with_devices=True); cpu.timer_enable = True
cpu._stop_reason = ""; cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1]-WIN[0])))
core.uc.mem_write(DRAM[0], bytes(cpu.mu.mem_read(DRAM[0], DRAM[1]-DRAM[0])))

reads = collections.Counter(); writes = collections.Counter()
rpc = {}; wpc = {}
def on_r(u, access, address, size, value, user):
    reads[address] += 1
    rpc.setdefault(address, u.reg_read(UC_ARM_REG_PC))
def on_w(u, access, address, size, value, user):
    writes[address] += 1
    wpc.setdefault(address, (u.reg_read(UC_ARM_REG_PC), value))
core.uc.hook_add(UC_HOOK_MEM_READ, on_r, begin=CB_LO, end=CB_HI - 1)
core.uc.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=CB_LO, end=CB_HI - 1)
mapped = []
def on_unmapped(u, access, address, size, value, user):
    page = address & ~0xFFF
    if page in mapped: return False
    try:
        u.mem_map(page, 0x1000); mapped.append(page); return True
    except Exception:
        return False
core.uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)
core._guard_limit = -1     # 关掉自带的补页（我们自己的钩子接管）

reason, err = "count", None
for step in range(1, 900):
    try:
        r = core.run(max_ins=5000, timeout_s=8.0)
    except UcError as e:
        err = str(e); reason = "uc-error"; break
    if r["reason"] != "count":
        reason = r["reason"]; break
print("停了 reason=%s err=%s 约 %d 条  PC=0x%08X SVC=%s" % (reason, err, step*5000, core.pc, dict(core.svc)))
print("自动补的页 %d 个: %s" % (len(mapped), ["0x%08X" % p for p in mapped[:12]]))
print()
print("== 0xCB000000 段：写 ==")
for a, n in sorted(writes.items()):
    pc, v = wpc[a]
    print("   0x%08X  写 %d 次  首值=0x%08X  pc=0x%08X" % (a, n, v, pc))
if not writes: print("   （没有写）")
print()
print("== 0xCB000000 段：读（前 25）==")
for a, n in sorted(reads.items(), key=lambda kv: -kv[1])[:25]:
    print("   0x%08X  读 %d 次  pc=0x%08X" % (a, n, rpc[a]))
print("   共 %d 个不同读地址，%d 次读" % (len(reads), sum(reads.values())))
