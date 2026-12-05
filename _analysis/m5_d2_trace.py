# -*- coding: utf-8 -*-
# M5-D2：补完能力与 +0x10 之后，drv_upload 究竟走到哪一步退出
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import *
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
OBJ67_18 = 0x40BBDBC8; SIB = 0x40B62868
DRV = 0x024F41A8; CAP = 0x4041E8D0
img = open(IMG,'rb').read()
cpu,_ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu; cpu.timer_enable = True
try: mu.mem_read(SCRATCH,4)
except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4,'little'))
cpu._stop_reason=''; cpu.resume(cpu.ins + 200_000)
mu.mem_write(OBJ67_18, SIB.to_bytes(4,'little'))
mu.mem_write(CAP, (1280).to_bytes(4,'little') + (720).to_bytes(4,'little'))
trace = []
first = {'done': False}
def hc(uc, a, sz, user):
    if a == DRV and not first['done']:
        r0 = uc.reg_read(UC_ARM_REG_R0); r1 = uc.reg_read(UC_ARM_REG_R1)
        r2 = uc.reg_read(UC_ARM_REG_R2); r3 = uc.reg_read(UC_ARM_REG_R3)
        sp = uc.reg_read(UC_ARM_REG_SP)
        st = [int.from_bytes(bytes(uc.mem_read(sp+i*4,4)),'little') for i in range(4)]
        print('drv 入口 r0=%08X r1=%08X r2=%d r3=%08X sp[0..3]=%s' %
              (r0, r1, r2, r3, ' '.join('%08X'%v for v in st)))
        try:
            old = int.from_bytes(bytes(uc.mem_read(r0+0x10,4)),'little')
            uc.mem_write(r0+0x10, (0).to_bytes(4,'little'))
            print('   补 +0x10: %08X -> 0' % old)
        except Exception as e: print('   patch err', e)
        first['done'] = True
    if 0x024F41A8 <= a <= 0x024F4430 and len(trace) < 400:
        trace.append(a)
mu.hook_add(UC_HOOK_CODE, hc, None, 0x024F41A8, 0x024F4430)
ok={'s':False}
def hs(uc,a,sz,user):
    if a==SENT: ok['s']=True; uc.emu_stop()
h=mu.hook_add(UC_HOOK_CODE, hs)
c0=mu.reg_read(UC_ARM_REG_CPSR); s0=mu.reg_read(UC_ARM_REG_SP)
l0=mu.reg_read(UC_ARM_REG_LR); p0=mu.reg_read(UC_ARM_REG_PC)
cpu._pending_irq=None; cpu._irq_due=False; cpu._due_irq=None; cpu._wfi_resume=None
t0=cpu.timer_enable; cpu.timer_enable=False
mu.reg_write(UC_ARM_REG_CPSR,(c0 & ~0x1F)|0x13|0xC0)
mu.reg_write(UC_ARM_REG_LR,SENT); mu.reg_write(UC_ARM_REG_SP,SCRATCH+SCRATCH_SZ-0x10)
mu.reg_write(UC_ARM_REG_R0,107); mu.reg_write(UC_ARM_REG_R1,0x01)
try: cpu.run(entry=0x0212A6E0, max_ins=cpu.ins+200_000)
except UcError: pass
finally:
    mu.hook_del(h); mu.reg_write(UC_ARM_REG_CPSR,c0); mu.reg_write(UC_ARM_REG_SP,s0)
    mu.reg_write(UC_ARM_REG_LR,l0); mu.reg_write(UC_ARM_REG_PC,p0)
    cpu.timer_enable=t0; cpu._stop_reason=''
cpu.timer_enable=True; cpu._stop_reason=''
try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins+400_000)
except UcError as e: print('UcError', e)
print('--- drv_upload 内执行到的 PC（按顺序，去重后）---')
seen = []
for a in trace:
    if a not in seen: seen.append(a)
print('  ' + ' '.join('%08X' % a for a in seen))
print('--- 命中 0x024F4408（通用错误出口）: %s' % ('0x024F4408' in ['%08X'%a for a in trace]))
