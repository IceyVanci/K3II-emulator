# -*- coding: utf-8 -*-
# M10-A1：把 96 个 TCB 的入口/等待对象分类 —— 视频/按键模块的任务到底存不存在
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
cpu,_ = S.restore(open(IMG,'rb').read(), S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu
TB, ST = 0x409F8008, 0xF0
A_BASE, A_ST = 0x40A01808, 0x20
B_BASE, B_ST = 0x40A03808, 0x28
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),'little')
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,1)),'little')
    except Exception: return None
def region(a):
    if a is None: return '?'
    if 0x02750000 <= a < 0x02760000: return 'video(0x0275)'
    if 0x0209B000 <= a < 0x020A0000: return 'keypad(0x0209)'
    if 0x02A50000 <= a < 0x02A80000: return 'app(0x02A5-7)'
    if 0x024B0000 <= a < 0x024C0000: return 'displayAPI(0x024B)'
    if 0x024F0000 <= a < 0x02500000: return 'displayDrv(0x024F)'
    if 0x02000000 <= a < 0x02100000: return 'kernel/low(0x0200-0x020F)'
    if 0x02100000 <= a < 0x03000000: return 'mid(0x0210-0x02FF)'
    return 'other'
rows = []
for s in range(96):
    b = TB + s*ST
    tid = u32(b+0x08)
    if tid is None: break
    ctx = u32(b+0x0C); st = u8(b+0x3B); wo = u32(b+0x4C); mk = u32(b+0x54); pr = u8(b+0x3A)
    entry = u32(ctx) if ctx else None
    rows.append((s, tid, pr, st, entry, wo, mk, ctx))
print('TCB 总数 = %d' % len(rows))
dist = collections.Counter(region(r[4]) for r in rows)
print('按入口区域分类：')
for k, v in dist.most_common():
    print('   %-22s %d' % (k, v))
print()
print('=== 入口落在 video / keypad / display 的任务 ===')
for r in rows:
    rg = region(r[4])
    if rg.startswith(('video','keypad','display')):
        wo = r[5]
        h = None
        if wo and A_BASE <= wo < A_BASE + A_ST*64:
            h = ('A', (wo - A_BASE)//A_ST + 1)
        elif wo and B_BASE <= wo < B_BASE + B_ST*64:
            h = ('B', (wo - B_BASE)//B_ST + 1)
        print('  slot=%-3d id=%-4d prio=%-3d st=%d entry=%08X %-22s wait=%08X handle=%s mask=%08X' %
              (r[0], r[1], r[2], r[3], r[4] or 0, rg, wo or 0, h, r[6] or 0))
