# -*- coding: utf-8 -*-
# S2-d：同时盯 0x40BBDBC8（对象+0x18 字段）与 0x40BBDBDC（对象+0x2C 标志字节）。
#   两种场景：整场启动 / 唤醒 66+67 之后。
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC)
from k3ii.engine import snapshot as S
from k3ii.engine.cpu import Cpu
IMG = os.path.join(here, 'p0_image.bin')
SNAP = os.path.join(root, '_checkpoints', 'boot.k3s')
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
FIELD, FLAG = 0x40BBDBC8, 0x40BBDBDC
def watch_boot():
    img = open(IMG, 'rb').read()
    cpu = Cpu(img, mode='strict', with_devices=True); cpu.timer_enable = True
    rec = []
    def on_w(u, a_, address, size, value, user):
        if len(rec) < 20: rec.append((cpu.ins, u.reg_read(UC_ARM_REG_PC), address, value & 0xFFFFFFFF))
    cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=FIELD, end=FIELD + 3)
    cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=FLAG, end=FLAG + 3)
    cpu._stop_reason = ''
    cpu.run(entry=0x02000200, max_ins=1_150_000_000)
    print('[整场启动] 命中 %d 次' % len(rec))
    for ins, pc, a, v in rec:
        print('   ins=%-11d pc=0x%08X  [0x%08X] = 0x%08X' % (ins, pc, a, v))
    print('')
def invoke(mu, cpu, entry, args, limit):
    ok = {'s': False}
    def hook(u, a, sz, user):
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
    except UcError: pass
    finally:
        mu.hook_del(h)
        mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
        mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
        cpu.timer_enable = t0; cpu._stop_reason = ''
def watch_wake():
    img = open(IMG, 'rb').read()
    cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
    mu = cpu.mu; cpu.timer_enable = True
    try: mu.mem_read(SCRATCH, 4)
    except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
    mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
    cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
    rec = []
    def on_w(u, a_, address, size, value, user):
        if len(rec) < 20: rec.append((cpu.ins, u.reg_read(UC_ARM_REG_PC), address, value & 0xFFFFFFFF))
    mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=FIELD, end=FIELD + 3)
    mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=FLAG, end=FLAG + 3)
    invoke(mu, cpu, 0x0212A6E0, [106, 1], 200_000)
    invoke(mu, cpu, 0x0212A6E0, [107, 1], 200_000)
    cpu.timer_enable = True; cpu._stop_reason = ''
    try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 5_000_000)
    except UcError: pass
    print('[唤醒 66+67 后] 命中 %d 次' % len(rec))
    for ins, pc, a, v in rec:
        print('   ins=%-11d pc=0x%08X  [0x%08X] = 0x%08X' % (ins, pc, a, v))
    print('   最终: +0x18 = 0x%08X  +0x2C 字节 = 0x%02X'
          % (int.from_bytes(bytes(mu.mem_read(FIELD, 4)), 'little'),
             bytes(mu.mem_read(FLAG, 1))[0]))
watch_boot()
watch_wake()
