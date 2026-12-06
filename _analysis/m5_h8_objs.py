# -*- coding: utf-8 -*-
# M5-H8：找显示设备对象实例（C++ 包装类：+0x0C 句柄 / +0x14 锁 / +0x2C 状态）
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
cpu,_ = S.restore(open(IMG,'rb').read(), S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),'little')
    except Exception: return None
def dump(name, base, n=14):
    print('%s @%08X' % (name, base))
    for i in range(0, n, 4):
        row = [u32(base + (i+j)*4) for j in range(4)]
        print('   +%02X: %s' % (i*4, '  '.join('%08X' % (v if v is not None else 0) for v in row)))
for name, addr in (('显示任务67 ctx+0x14 指向', 0x40B627D0),
                    ('显示任务68 ctx+0x18 指向', 0x40B62830),
                    ('我们改过的 SIB', 0x40B62868),
                    ('描述符', 0x40B6280C),
                    ('模式对象(旧探针用过)', 0x40BBDC40),
                    ('对象67', 0x40BBDBB0),
                    ('对象66', 0x40BBDA60)):
    dump(name, addr)
    print()
