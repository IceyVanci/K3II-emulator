# -*- coding: utf-8 -*-
"""X-23：A9 启动过程中到底有没有「释放片内第二核（C-Core）」？

C-Core 的释放约定（见主文档 §74）：A9 往 0xC0001FFC 写 0xA55A5AA5。
本脚本监视 0xC0000000-0xC0002000 的读写，以及 0x02020000-0x02120000（C-Core 镜像）所在内存的变化。
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ, UC_HOOK_MEM_UNMAPPED
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()

cpu = Cpu(data, mode="strict", with_devices=True)
cpu.timer_enable = True
w = collections.Counter(); r = collections.Counter(); un = collections.Counter()
fw = []
def on_w(u, access, address, size, value, user):
    if 0xC0000000 <= address < 0xC0002000:
        w[address] += 1
        if len(fw) < 40: fw.append((cpu.ins, u.reg_read(UC_ARM_REG_PC), address, value))
def on_r(u, access, address, size, value, user):
    if 0xC0000000 <= address < 0xC0002000:
        r[address] += 1
def on_un(u, access, address, size, value, user):
    un[(address >> 12) << 12] += 1
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
cpu.mu.hook_add(UC_HOOK_MEM_READ, on_r)
cpu.mu.hook_add(UC_HOOK_MEM_UNMAPPED, on_un)
t0 = time.time()
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print("跑到 ins=%d ticks=%d (%.0fs) stop=%s" % (cpu.ins, cpu.timer_ticks, time.time()-t0, cpu._stop_reason))
print()
print("== 0xC0000000-0xC0002000 写 ==")
for a, n in sorted(w.items()): print("   0x%08X  %d 次" % (a, n))
if not w: print("   （没有任何写）")
print("== 前若干写记录 ==")
for ins, pc, a, v in fw:
    print("   ins=%-12d pc=0x%08X [0x%08X] = 0x%08X" % (ins, pc, a, v))
print()
print("== 0xC0000000-0xC0002000 读 ==")
for a, n in sorted(r.items()): print("   0x%08X  %d 次" % (a, n))
if not r: print("   （没有任何读）")
print()
print("== 未映射访问（前 20 个页）==")
for a, n in sorted(un.items())[:20]: print("   0x%08X  %d 次" % (a, n))
if not un: print("   （无）")
