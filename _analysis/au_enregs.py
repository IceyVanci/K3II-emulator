# -*- coding: utf-8 -*-
# AU：逐寄存器看 8 个中断使能寄存器各自被写成什么（本轮新增的记录字段）
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
clk = None
for d in cpu.router.devices:
    if d.base == 0xF8100000: clk = d
hist = []
orig = clk.write
def wrapper(off, value, size=4):
    o = off & ~3
    if 0xF8101100 <= o < 0xF8101120 and len(hist) < 40:
        hist.append((cpu.ins, o, value & 0xFFFFFFFF))
    return orig(off, value, size)
clk.write = wrapper
def u32(a):
    try: return int.from_bytes(bytes(cpu.mu.mem_read(a, 4)), 'little')
    except Exception: return None
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('跑到 ins=%d ticks=%d' % (cpu.ins, cpu.timer_ticks))
regs = getattr(clk, 'en_regs', None)
print('')
print('8 个使能寄存器的最终值（0xF8101100 + i*4）：')
if regs is None:
    print('   （没有逐寄存器记录）')
else:
    for i, v in enumerate(regs):
        bits = [b for b in range(32) if v >> b & 1]
        print('   [0x%08X] = 0x%08X  位: %s' % (0xF8101100 + i * 4, v, bits))
print('')
print('写历史（前 40 条）：')
for ins, o, v in hist:
    print('   ins=%-11d [0x%08X] <- 0x%08X' % (ins, o, v))
