# -*- coding: utf-8 -*-
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
import k3ii.devices.dpu as DPU
print('IDENT_REGISTERS =', DPU.IDENT_REGISTERS)
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
cpu,_ = S.restore(open(IMG,'rb').read(), S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu
r = cpu.router
print('router 设备表：')
for d in r.devices:
    if getattr(d, 'name', '') == 'dpu' or d.base == 0x20800000:
        print('   %-8s base=%08X size=%06X class=%s' % (d.name, d.base, d.size, type(d).__name__))
v = int.from_bytes(bytes(mu.mem_read(0x20800514, 4)), 'little')
print('mem_read(0x20800514) = %08X' % v)
d = None
for x in r.devices:
    if x.base == 0x20800000: d = x; break
if d is not None:
    print('device.read(0x514) = %08X' % d.read(0x514))
    print('ident_reads =', getattr(d, 'ident_reads', 'NA'))
    print('name =', getattr(d, 'name', '?'), 'module =', type(d).__module__)
else:
    print('没找到 base=0x20800000 的设备')
    for x in r.devices[:60]:
        print('   %-10s %08X size=%06X' % (x.name, x.base, x.size))
