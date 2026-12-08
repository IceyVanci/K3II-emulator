# -*- coding: utf-8 -*-
# M8-A1：**全新启动**（不依赖检查点）能否走到 pump —— 决定演示能否自带出帧
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UcError
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
IMG = os.path.join(here,'p0_image.bin')
SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
STUB = SCRATCH + 0x7FF0; SENT = SCRATCH + 0x4000
PUMP = 0x024F4ABC; API = 0x024B73C0; DRV = 0x024F41A8; LAYER = 0x024F4D14
REGS = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4,
        UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9,
        UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR,
        UC_ARM_REG_PC, UC_ARM_REG_CPSR]
cpu = Cpu(open(IMG,'rb').read(), mode='strict', with_devices=True)
cpu.timer_enable = True; cpu._stop_reason = ''
st = cpu.run(entry=0x02000200, max_ins=3_600_000)
print('启动 ins=%d stop=%s' % (cpu.ins, cpu._stop_reason or 'max'))
uc = cpu.mu
try: uc.mem_read(SCRATCH,4)
except Exception: uc.mem_map(SCRATCH, SCRATCH_SZ)
uc.mem_write(STUB, (0xEAFFFFFE).to_bytes(4,'little'))
uc.mem_write(SENT, (0xEAFFFFFE).to_bytes(4,'little'))
hits = collections.Counter()
for t, n in ((PUMP,'pump'), (API,'api'), (DRV,'drv'), (LAYER,'layer')):
    def mk(nm):
        def f(u, a, sz, user): hits[nm] += 1
        return f
    uc.hook_add(UC_HOOK_CODE, mk(n), None, t, t)
# 投递事件 107/0x01（干净上下文）
saved = [uc.reg_read(r) for r in REGS]
c0 = uc.reg_read(UC_ARM_REG_CPSR)
cpu._pending_irq=None; cpu._irq_due=False; cpu._due_irq=None; cpu._wfi_resume=None
t0 = cpu.timer_enable; cpu.timer_enable = False
uc.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
uc.reg_write(UC_ARM_REG_LR, SENT); uc.reg_write(UC_ARM_REG_SP, SCRATCH + 0x3000)
uc.reg_write(UC_ARM_REG_R0, 107); uc.reg_write(UC_ARM_REG_R1, 0x01)
try: cpu.run(entry=0x0212A6E0, max_ins=cpu.ins + 200_000)
except UcError as e: print('deliver UcError', e)
for r, v in zip(REGS, saved): uc.reg_write(r, v)
cpu.timer_enable = t0; cpu._stop_reason = ''
print('投递后：' + ' '.join('%s=%d' % (k, v) for k, v in hits.items()))
cpu.timer_enable = True; cpu._stop_reason = ''
try: cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 400_000)
except UcError as e: print('run UcError', e)
print('总：' + ' '.join('%s=%d' % (k, v) for k, v in hits.items()))
print('状态块: ' + ' '.join('%08X' % int.from_bytes(bytes(uc.mem_read(0x4041E878+4*i,4)),'little') for i in range(8)))
