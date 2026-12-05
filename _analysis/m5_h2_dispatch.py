# -*- coding: utf-8 -*-
# M5-H2：TCB 表里的 dispatch 指针 —— 显示服务是不是某个任务的入口
import sys, os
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
def u8(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,1)),'little')
    except Exception: return None
print('%-4s %-5s %-5s %-4s %-10s %-9s %-10s %-10s' % ('slot','id','prio','st','dispatch','sp?','mask','waitobj'))
for s in range(0, 96):
    b = TB + s*ST
    tid = u32(b+0x08)
    if tid is None: break
    pr = u8(b+0x3A); st = u8(b+0x3B)
    dp = u32(b+0x40); mk = u32(b+0x54); wo = u32(b+0x4C); sp = u32(b+0xE0)
    if 58 <= s <= 74 or tid in (105,106,107):
        print('%-4d %-5d %-5d %-4d %-10s %-9s %-10s %-10s' %
              (s, tid, pr, st, ('%08X'%dp) if dp else '-', ('%08X'%sp) if sp else '-',
               ('%08X'%mk) if mk is not None else '-', ('%08X'%wo) if wo else '-'))
