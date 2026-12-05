# -*- coding: utf-8 -*-
# R1：表 B 对象到底怎么被“信号”？先看它的完整字段，再看整场启动它被写过什么。
import sys, os, gc, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
from k3ii.engine.cpu import Cpu
TB, ST = 0x409F8008, 0xF0
OBJ = 0x40A03808
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu0, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu0 = cpu0.mu
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
print('表 B 首个对象 0x%08X 的字段（检查点态）：' % OBJ)
for off in range(0, 0x28, 4):
    print('   +0x%02X = 0x%08X' % (off, u32(mu0, OBJ + off) or 0))
print('')
# 谁挂在它的等待链上？找哪个 TCB 的 +0x4C 指向它
for slot in range(96):
    t = TB + slot * ST
    try: st = bytes(mu0.mem_read(t + 0x3B, 1))[0]
    except Exception: break
    o = u32(mu0, t + 0x4C)
    if o == OBJ:
        print('   槽 %d 的 TCB(0x%08X) 等待对象 = 本对象；其 +0x00/+0x04 = 0x%08X/0x%08X'
              % (slot, t, u32(mu0, t + 0x00) or 0, u32(mu0, t + 0x04) or 0))
del cpu0; gc.collect()
cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
recs = []; cnt = collections.Counter()
def on_w(u, access, address, size, value, user):
    off = address - OBJ
    cnt[off] += 1
    if len(recs) < 30:
        recs.append((cpu.ins, cpu.timer_ticks, u.reg_read(UC_ARM_REG_PC), off, value & 0xFFFFFFFF))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=OBJ, end=OBJ + 0x27)
cpu._stop_reason = ''
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print('')
print('整场启动里该对象被写 %d 次，按偏移：%s' % (sum(cnt.values()), dict(sorted(cnt.items()))))
for ins, t, pc, off, v in recs[:30]:
    print('   ins=%-11d t=%-5d pc=0x%08X [+0x%02X]=0x%08X' % (ins, t, pc, off, v))
