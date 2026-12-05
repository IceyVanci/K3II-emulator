# -*- coding: utf-8 -*-
# A-1：为「用固件自己的 event_set 唤醒任务」这个实验做可行性核对：
#   1) 0x0212A6E0 的签名与内部结构
#   2) 句柄 -> 对象地址的换算公式（两张表）
#   3) 关键等待任务的句柄与掩码
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def dump(a, n, label):
    print('=' * 70); print('%s 0x%08X' % (label, a)); print('=' * 70)
    off = a - BASE
    cnt = 0
    for ins in md.disasm(data[off:off+4*n], a):
        print('   0x%08X  %-8s %s' % (ins.address, ins.mnemonic, ins.op_str)); cnt += 1
    if cnt == 0: print('   （数据）')
    print('')
dump(0x0212A6E0, 22, 'event_set')
from k3ii.engine import snapshot as S
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
TB, ST = 0x409F8008, 0xF0
# 表 A：基址 0x40A01808、步长 0x20。实测句柄至少到 121（0x40A02708），所以上限取 256 而不是 80
#（上一版 NB=80 把 0x40A01E08 之后的都判成“不在表里”，是脚本的错，不是布局的错）。
TA, SA, NB = 0x40A01808, 0x20, 256
T2, S2, N2 = 0x40A03808, 0x28, 60
print('== 关键任务：等待对象 / 句柄 / 掩码 ==')
print('槽  等待对象      表   句柄  掩码        模式  状态')
for slot in (65, 66, 67, 69, 73, 18, 19):
    t = TB + slot * ST
    obj = u32(t + 0x4C); mask = u32(t + 0x54); mode = u32(t + 0x58)
    st = bytes(mu.mem_read(t + 0x3B, 1))[0]
    if not (obj and 0x40000000 <= obj < 0x40C00000):
        print('%2d  0x%08X  （不是对象）' % (slot, obj or 0)); continue
    if TA <= obj < TA + NB * SA:
        tbl = 'A(0x20)'; h = (obj - TA) // SA + 1
    elif T2 <= obj < T2 + S2 * N2:
        tbl = 'B(0x28)'; h = (obj - T2) // S2 + 1
    else:
        tbl = '?'; h = -1
    print('%2d  0x%08X  %-8s %4d  0x%08X  %d    %d' % (slot, obj, tbl, h, mask or 0, mode or 0, st))
print('')
print('== 对象 +0x08 里存的 id 是否等于按公式算出的句柄 ==')
for slot in (65, 66, 67, 69, 73):
    t = TB + slot * ST
    obj = u32(t + 0x4C)
    if not (obj and 0x40000000 <= obj < 0x40C00000): continue
    stored = u32(obj + 0x08)
    if TA <= obj < TA + NB * SA: h = (obj - TA) // SA + 1
    elif T2 <= obj < T2 + S2 * N2: h = (obj - T2) // S2 + 1
    else: h = -1
    print('   槽 %2d 对象 0x%08X: +0x08=%s  公式=%d  %s'
          % (slot, obj, stored, h, 'OK' if stored == h else '不符'))
