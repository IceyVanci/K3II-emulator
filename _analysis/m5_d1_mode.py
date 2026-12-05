# -*- coding: utf-8 -*-
# M5-D1：drv_upload 入口处补「面板能力 + 描述符 +0x10」，看提交是否出现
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
DRV = 0x024F41A8; API = 0x024B73C0; LAYER = 0x024F4D14
CAP = 0x4041E8D0
def run_case(label, cap, zero_f10, run_ins):
    img = open(IMG,'rb').read()
    cpu,_ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
    mu = cpu.mu; cpu.timer_enable = True
    try: mu.mem_read(SCRATCH,4)
    except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
    mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4,'little'))
    cpu._stop_reason=''; cpu.resume(cpu.ins + 200_000)
    mu.mem_write(OBJ67_18, SIB.to_bytes(4,'little'))
    if cap is not None:
        mu.mem_write(CAP, cap[0].to_bytes(4,'little') + cap[1].to_bytes(4,'little'))
    calls = collections.Counter(); dpu = collections.Counter(); commits = {'n':0}; seen = []
    def hc(uc, a, sz, user):
        if a in (API, DRV, LAYER):
            calls[a] += 1
        if a == DRV and zero_f10 and len(seen) < 4:
            r8 = uc.reg_read(UC_ARM_REG_R0)
            seen.append(r8)
            try:
                old = int.from_bytes(bytes(uc.mem_read(r8+0x10,4)),'little')
                uc.mem_write(r8+0x10, (0).to_bytes(4,'little'))
                print('    [patch] drv 描述符 %08X +0x10: %08X -> 0' % (r8, old))
            except Exception as e:
                print('    [patch] 读 %08X 失败 %s' % (r8, e))
    def hw(uc, a, address, size, value, user):
        if 0x20800000 <= address < 0x20830000:
            dpu[address] += 1
            if address == 0x2080001C: commits['n'] += 1
    mu.hook_add(UC_HOOK_CODE, hc, None, API, API)
    mu.hook_add(UC_HOOK_CODE, hc, None, DRV, DRV)
    mu.hook_add(UC_HOOK_CODE, hc, None, LAYER, LAYER)
    mu.hook_add(UC_HOOK_MEM_WRITE, hw, None, 0x20800000, 0x2082FFFF)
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
    try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins+run_ins)
    except UcError as e: print('   UcError', e)
    frames = 0
    for d in cpu.router.devices:
        if hasattr(d,'frames'): frames = len(d.frames); break
    print('%-38s api=%d drv=%d layer=%d commits=%d dpu=%d frames=%d' %
          (label, calls[API], calls[DRV], calls[LAYER], commits['n'], sum(dpu.values()), frames))
run_case('A 对照（不补）', None, False, 400_000)
run_case('B 能力=(1280,720)', (1280,720), False, 400_000)
run_case('C 能力+(+0x10)=0', (1280,720), True, 400_000)
run_case('D 只 (+0x10)=0', None, True, 400_000)
