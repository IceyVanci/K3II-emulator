# -*- coding: utf-8 -*-
# M5-C2：读 TCB 表，看 105/106/107 的等待掩码/状态/等待对象
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
img = open(IMG,'rb').read()
cpu,_ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu
TB, ST = 0x409F8008, 0xF0
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),'little')
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,1)),'little')
    except Exception: return None
print('%-3s %-6s %-4s %-4s %-10s %-10s %-10s %-10s %-10s' % ('slot','id','prio','st','dispatch','waitobj','mask','mode','result'))
rows = []
for s in range(96):
    b = TB + s*ST
    tid = u32(b+0x08)
    if tid is None: break
    pr = u8(b+0x3A); st = u8(b+0x3B)
    dp = u32(b+0x40); wo = u32(b+0x4C); mk = u32(b+0x54); md = u32(b+0x58); rs = u32(b+0x5C)
    rows.append((s,tid,pr,st,dp,wo,mk,md,rs))
print('共 %d 个 TCB' % len(rows))
for r in rows:
    if r[1] in (105,106,107):
        print('%-3d %-6d %-4s %-4s %-10s %-10s %-10s %-10s %-10s' %
              (r[0], r[1], r[2], r[3], '%08X'%r[4] if r[4] else '-',
               '%08X'%r[5] if r[5] else '-', '%08X'%r[6] if r[6] is not None else '-',
               '%08X'%r[7] if r[7] is not None else '-', '%08X'%r[8] if r[8] else '-'))
print('--- 掩码位数最少的 12 个等待者 ---')
def pc(x):
    return bin(x & 0xFFFFFFFF).count('1')
waiters = [r for r in rows if r[3] == 2]
waiters.sort(key=lambda r: pc(r[6] or 0))
for r in waiters[:12]:
    print('  id=%-4d slot=%-3d prio=%-3d mask=%08X popcnt=%-2d mode=%s obj=%s' %
          (r[1], r[0], r[2], r[6] or 0, pc(r[6] or 0),
           '%08X'%(r[7] or 0), '%08X'%(r[5] or 0)))
print('--- 状态分布 ---')
dist = {}
for r in rows: dist[r[3]] = dist.get(r[3],0)+1
print('  ' + '  '.join('%s:%d' % (k, dist[k]) for k in sorted(dist)))
