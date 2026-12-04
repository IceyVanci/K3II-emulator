# -*- coding: utf-8 -*-
# W-12：0x02753C3C = “取模式位（缓存）”，读的是 **[0xD0002044] & 0xF**（首次调用后写死）。
#   我们的模型里这个寄存器恒为 0 -> 模式被缓存成 0。扫 0..15，看有没有哪个值改变行为。
import sys, os, gc, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine.cpu import Cpu
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
REG = 0xD0002044
def dist(mu):
    c = collections.Counter()
    for s in range(NSLOT):
        try: c[int.from_bytes(bytes(mu.mem_read(TB+s*ST+0x3B, 1)), 'little')] += 1
        except Exception: break
    return dict(sorted(c.items()))
print('值  ins        停止        控制台        设备写  TCB')
base = None
for v in list(range(16)) + [None]:
    cpu = Cpu(img, mode='strict', with_devices=True)
    cpu.timer_enable = True
    if v is not None:
        dev = None
        for d in cpu.router.devices:
            if d.base <= REG < d.base + d.size: dev = d; break
        if dev is not None and hasattr(dev, 'set_word'):
            dev.set_word(REG - dev.base, v)
        try: cpu.mu.mem_write(REG, v.to_bytes(4, 'little'))
        except Exception: pass
    cpu._stop_reason = ''
    cpu.run(entry=0x02000200, max_ins=50_000_000)
    uart = ''
    for d in cpu.router.devices:
        if hasattr(d, 'get_text'): uart = d.get_text(); break
    row = (cpu.ins, cpu._stop_reason, repr(uart[:14]), cpu.writes if hasattr(cpu, 'writes') else -1, dist(cpu.mu))
    if v is None: base = row
    print('%-4s %-11d %-11s %-14s %-7s %s' % ('-' if v is None else v, row[0], row[1], row[2], row[3], row[4]))
    del cpu; gc.collect()
print('')
print('一致：无差异的对照行为 %s' % (base,))
