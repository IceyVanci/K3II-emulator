# -*- coding: utf-8 -*-
# P7：唤醒槽 67 之后，它到底在哪一步跳到 0 地址？—— 用 PC 环形缓冲抓现场。
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC)
from k3ii.engine import snapshot as S
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
IMG = os.path.join(here, 'p0_image.bin')
SNAP = os.path.join(root, '_checkpoints', 'boot.k3s')
SENT = 0x40BFF000
SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
def mk_invoke(mu, cpu):
    def invoke(entry, args, limit):
        ok = {'s': False}
        def hook(u, a, size, user):
            if a == SENT: ok['s'] = True; u.emu_stop()
        h = mu.hook_add(UC_HOOK_CODE, hook)
        c0 = mu.reg_read(UC_ARM_REG_CPSR); s0 = mu.reg_read(UC_ARM_REG_SP)
        l0 = mu.reg_read(UC_ARM_REG_LR); p0 = mu.reg_read(UC_ARM_REG_PC)
        cpu._pending_irq = None; cpu._irq_due = False; cpu._due_irq = None; cpu._wfi_resume = None
        t0 = cpu.timer_enable; cpu.timer_enable = False
        mu.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
        mu.reg_write(UC_ARM_REG_LR, SENT); mu.reg_write(UC_ARM_REG_SP, SCRATCH + SCRATCH_SZ - 0x10)
        mu.reg_write(UC_ARM_REG_R0, args[0]); mu.reg_write(UC_ARM_REG_R1, args[1])
        try: cpu.run(entry=entry, max_ins=cpu.ins + limit)
        except UcError as e: ok['e'] = str(e)
        finally:
            mu.hook_del(h)
            mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
            mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
            cpu.timer_enable = t0; cpu._stop_reason = ''
        return ok
    return invoke
img = open(IMG, 'rb').read()
cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu; cpu.timer_enable = True
try: mu.mem_read(SCRATCH, 4)
except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
invoke = mk_invoke(mu, cpu)
r = invoke(0x0212A6E0, [107, 0x01], 200_000)
print('唤醒槽 67 =', r)
cpu.timer_enable = True; cpu._stop_reason = ''
ring = collections.deque(maxlen=4000)
stop = {'at': None}
def on_c(u, address, size, user):
    ring.append((address, u.reg_read(UC_ARM_REG_LR), u.reg_read(UC_ARM_REG_CPSR)))
    if address == 0 and stop['at'] is None:
        stop['at'] = len(ring)
        u.emu_stop()
mu.hook_add(UC_HOOK_CODE, on_c, begin=0, end=0xFFFFFFFF)
for step in range(200):
    cpu._stop_reason = ''
    try:
        cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 50_000)
    except UcError as e:
        print('UcError:', e); break
    if stop['at'] is not None: break
    if cpu._stop_reason == 'idle-wfi':
        cpu._wfi_resume = None
print('是否到达 0 地址:', stop['at'] is not None, ' 最终 PC=0x%08X' % mu.reg_read(UC_ARM_REG_PC))
print('')
seq = list(ring)
print('最后 30 条 PC（含 LR）：')
for a, lr, cpsr in seq[-30:]:
    print('   0x%08X  lr=0x%08X  mode=0x%02X' % (a, lr, cpsr & 0x1F))
print('')
# 找最后一次非顺序跳转
for i in range(len(seq) - 1, max(0, len(seq) - 400), -1):
    a0 = seq[i - 1][0]; a1 = seq[i][0]
    if a1 != a0 + 4 and a1 != 0:
        print('最后一次非顺序跳转: 0x%08X -> 0x%08X  lr=0x%08X' % (a0, a1, seq[i][1]))
        lo = a0 - 0x20
        off = lo - BASE
        if 0 <= off < len(data) - 0x60:
            for ins in md.disasm(data[off:off + 0x60], lo):
                mk = '   <<<' if ins.address == a0 else ''
                print('   0x%08X  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, mk))
        break
