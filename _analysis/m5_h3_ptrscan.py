# -*- coding: utf-8 -*-
# M5-H3：RAM 里谁指向显示模块代码（0x024F0000-0x02500000），以及三个显示任务的上下文对象
import sys, os, struct, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
cpu,_ = S.restore(open(IMG,'rb').read(), S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu
TB, ST = 0x409F8008, 0xF0
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),'little')
    except Exception: return None
print('=== 显示任务的上下文对象 ===')
for s in (65, 66, 67):
    b = TB + s*ST
    tid = u32(b+0x08); ctx = u32(b+0x0C); wo = u32(b+0x4C); mk = u32(b+0x54); st = u32(b+0xE0)
    print('slot %d id=%d ctx=%08X mask=%08X waitobj=%08X savedsp=%08X' % (s, tid, ctx or 0, mk or 0, wo or 0, st or 0))
    if ctx:
        vals = [u32(ctx+i*4) for i in range(14)]
        print('   ctx 前 14 字: ' + ' '.join('%08X' % (v or 0) for v in vals))
print()
print('=== RAM 0x40000000-0x41000000 里指向 0x024F3000-0x02500000 的字 ===')
hits = []
for a in range(0x40000000, 0x41000000, 4):
    v = u32(a)
    if v is not None and 0x024F3000 <= v < 0x02500000:
        hits.append((a, v))
print('  命中 %d 处' % len(hits))
for a, v in hits[:40]:
    print('   %08X -> %08X' % (a, v))
print()
print('=== 这些指针里，值落在 0x024F0000-0x024F4000 的（服务层）===')
for a, v in hits:
    if v < 0x024F4000:
        print('   %08X -> %08X' % (a, v))
