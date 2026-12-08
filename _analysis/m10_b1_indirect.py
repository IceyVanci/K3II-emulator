# -*- coding: utf-8 -*-
# M10-B1：全局捕获**间接调用**（blx reg / ldr pc），看有没有人进入 video / keypad 模块
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import *
from k3ii.engine import snapshot as S
SNAP = os.path.join(root,'_checkpoints','boot.k3s')
# 1) 扫出所有间接跳转指令地址
sites = []
for o in range(0, len(img)-4, 4):
    w = int.from_bytes(img[o:o+4],'little')
    if (w & 0xFFFFFFF0) == 0xE12FFF30:          # blx Rm
        sites.append((BASE+o, (w & 0xF)))
    elif (w & 0x0F7FF000) == 0x051FF000:        # ldr pc,[Rn,#imm]
        sites.append((BASE+o, 15))
print('间接跳转指令 %d 处' % len(sites))
cpu,_ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu; cpu.timer_enable = True
VID = (0x02750000, 0x02760000)
KEY = (0x0209B000, 0x020A0000)
hits = collections.Counter()
def mk(pc, rm):
    def f(uc, a, sz, user):
        if rm == 15:
            tgt = None
        else:
            tgt = uc.reg_read(getattr(UC_ARM_REG_R0) + rm) if rm < 13 else None
        lr = uc.reg_read(UC_ARM_REG_LR)
        hits[(a, tgt if tgt is not None else -1, lr)] += 1
    return f
for pc, rm in sites:
    mu.hook_add(UC_HOOK_CODE, mk(pc, rm), None, pc, pc)
cpu.resume(cpu.ins + 2_000_000)
print('窗口内间接跳转执行 %d 次，不同 (pc,target,lr) %d 组' % (sum(hits.values()), len(hits)))
vin = [(k, n) for k, n in hits.items() if k[1] >= 0 and VID[0] <= k[1] < VID[1]]
kin = [(k, n) for k, n in hits.items() if k[1] >= 0 and KEY[0] <= k[1] < KEY[1]]
print('  进入 video 模块: %d 组' % len(vin))
for (pc, tgt, lr), n in vin[:10]:
    print('     pc=%08X -> %08X (lr=%08X) n=%d' % (pc, tgt, lr, n))
print('  进入 keypad 模块: %d 组' % len(kin))
for (pc, tgt, lr), n in kin[:10]:
    print('     pc=%08X -> %08X (lr=%08X) n=%d' % (pc, tgt, lr, n))
print('  样例（前 10 组任意目标）:')
for (pc, tgt, lr), n in list(hits.items())[:10]:
    print('     pc=%08X -> %s (lr=%08X) n=%d' % (pc, ('%08X'%tgt) if tgt >= 0 else '?', lr, n))
