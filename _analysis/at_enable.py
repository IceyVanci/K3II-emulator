# -*- coding: utf-8 -*-
# AT：中断使能窗口 0xF8101100..0xF8101120 —— 固件到底打开了哪些中断线？
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
clk = None
for d in cpu.router.devices:
    if d.base == 0xF8100000:
        clk = d
print('ClockBlock.irq_enable_bits = 0x%08X' % getattr(clk, 'irq_enable_bits', 0))
b = getattr(clk, 'irq_enable_bits', 0)
on = [i for i in range(32) if b >> i & 1]
print('已打开的中断号：%s' % on)
print('')
print('使能窗口寄存器内容：')
any_on = False
for a in range(0xF8101100, 0xF8101120, 4):
    v = u32(a)
    if v is None: continue
    print('   [0x%08X] = 0x%08X' % (a, v))
    if v: any_on = True
if not any_on:
    print('   （全部为 0）')
