# -*- coding: utf-8 -*-
# M6-B1：完整上电后，**让显示任务自己**再跑一次（不重放），看它是否自己出帧
import sys, os, struct, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import *
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
STUB = SCRATCH + 0x7FF0; SENT = SCRATCH + 0x4000; CFGB = SCRATCH + 0x5000; MODEB = SCRATCH + 0x6000
PUMP = 0x024F4ABC; INIT = 0x024B6FE8; CLAIM = 0x024B73BC; SETMODE = 0x024F320C; SETLAYERS = 0x024F3C20
DRV = 0x024F41A8; LAYER = 0x024F4D14; API = 0x024B73C0
STATE = 0x4041E878; OBJ67_18 = 0x40BBDBC8; SIB = 0x40B62868
REGS = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4,
        UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9,
        UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR,
        UC_ARM_REG_PC, UC_ARM_REG_CPSR]
BUSY = {'v': False}; AT_STUB = {'v': False}
def u32(uc, a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),'little')
    except Exception: return None
def call_ctx(uc, cpu, fn, r0=0, r1=0, r2=0, r3=0, limit=80_000):
    BUSY['v'] = True; AT_STUB['v'] = False
    saved = [uc.reg_read(r) for r in REGS]
    uc.reg_write(UC_ARM_REG_LR, STUB)
    uc.reg_write(UC_ARM_REG_R0, r0); uc.reg_write(UC_ARM_REG_R1, r1)
    uc.reg_write(UC_ARM_REG_R2, r2); uc.reg_write(UC_ARM_REG_R3, r3)
    try: cpu.run(entry=fn, max_ins=cpu.ins + limit)
    except UcError: pass
    finally:
        ret = uc.reg_read(UC_ARM_REG_R0) if AT_STUB['v'] else None
        for r, v in zip(REGS, saved): uc.reg_write(r, v)
        cpu._stop_reason = ''; BUSY['v'] = False
    return ret
def deliver(uc, cpu):
    saved = [uc.reg_read(r) for r in REGS]
    c0 = uc.reg_read(UC_ARM_REG_CPSR)
    cpu._pending_irq=None; cpu._irq_due=False; cpu._due_irq=None; cpu._wfi_resume=None
    t0 = cpu.timer_enable; cpu.timer_enable = False
    uc.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
    uc.reg_write(UC_ARM_REG_LR, SENT); uc.reg_write(UC_ARM_REG_SP, SCRATCH + 0x3000)
    uc.reg_write(UC_ARM_REG_R0, 107); uc.reg_write(UC_ARM_REG_R1, 0x01)
    try: cpu.run(entry=0x0212A6E0, max_ins=cpu.ins + 200_000)
    except UcError: pass
    for r, v in zip(REGS, saved): uc.reg_write(r, v)
    cpu.timer_enable = t0; cpu._stop_reason = ''
def build_cfg():
    buf = bytearray(0x40)
    buf[0] = 2; buf[1] = 2; buf[0x1C] = 0x10; buf[0x1D] = 1
    struct.pack_into('<I', buf, 0xC, 1280); struct.pack_into('<I', buf, 0x10, 720)
    struct.pack_into('<I', buf, 0x14, 640); struct.pack_into('<I', buf, 0x18, 720)
    o = 0x20
    struct.pack_into('<I', buf, o+8, 320); struct.pack_into('<I', buf, o+0xC, 240)
    struct.pack_into('<H', buf, o+0x10, 1)
    struct.pack_into('<H', buf, o+0x12, 0x7FFF); struct.pack_into('<H', buf, o+0x14, 0x7FFF)
    buf[o+0x16] = 4; buf[o+0x17] = 2; buf[o+0x18] = 2
    return bytes(buf)
cpu,_ = S.restore(open(IMG,'rb').read(), S.read(SNAP), mode='strict', with_devices=True)
uc = cpu.mu; cpu.timer_enable = True
try: uc.mem_read(SCRATCH,4)
except Exception: uc.mem_map(SCRATCH, SCRATCH_SZ)
uc.mem_write(STUB, (0xEAFFFFFE).to_bytes(4,'little'))
uc.mem_write(SENT, (0xEAFFFFFE).to_bytes(4,'little'))
cpu.resume(cpu.ins + 200_000)
uc.mem_write(OBJ67_18, SIB.to_bytes(4,'little'))
def on_stub(u, a, size, user):
    if a == STUB:
        AT_STUB['v'] = True; u.emu_stop()
uc.hook_add(UC_HOOK_CODE, on_stub, None, STUB, STUB)
calls = collections.Counter(); commits = {'n':0}
def on_f(u, a, size, user):
    calls[a] += 1
    if a == API and calls[a] <= 6:
        lr = u.reg_read(UC_ARM_REG_LR)
        r0 = u.reg_read(UC_ARM_REG_R0); r1 = u.reg_read(UC_ARM_REG_R1)
        r2 = u.reg_read(UC_ARM_REG_R2); r3 = u.reg_read(UC_ARM_REG_R3)
        sp = u.reg_read(UC_ARM_REG_SP)
        print('   API 命中#%d lr=%08X r0=%08X r1=%08X r2=%08X r3=%08X' % (calls[a], lr, r0, r1, r2, r3))
        try:
            ws = [int.from_bytes(bytes(u.mem_read(sp + 4*i, 4)), 'little') for i in range(4)]
            print('        sp[0..3]=%s' % ' '.join('%08X' % w for w in ws))
        except Exception: pass
for t in (API, DRV, LAYER):
    uc.hook_add(UC_HOOK_CODE, on_f, None, t, t)
def hw(u, a, address, size, value, user):
    if address == 0x2080001C: commits['n'] += 1
uc.hook_add(UC_HOOK_MEM_WRITE, hw, None, 0x20800000, 0x2082FFFF)
done = {'v': False}
def on_pump(u, addr, size, user):
    if BUSY['v'] or done['v']: return
    done['v'] = True
    call_ctx(u, cpu, INIT); call_ctx(u, cpu, CLAIM)
    u.mem_write(MODEB, b''.join(struct.pack('<I', x) for x in [0,0,0,1280,720,0,0,1280,720]))
    r = call_ctx(u, cpu, SETMODE, 1, MODEB)
    call_ctx(u, cpu, CLAIM)
    u.mem_write(CFGB, build_cfg())
    r2 = call_ctx(u, cpu, SETLAYERS, CFGB, 0)
    print('  上电完成：setmode=%s setlayers=%s  state: %s' % (r, r2,
          ' '.join('%08X' % (u32(u, STATE+4*i) or 0) for i in range(8))))
    print('  上电期间：api=%d drv=%d layer=%d commits=%d' % (calls[API], calls[DRV], calls[LAYER], commits['n']))
uc.hook_add(UC_HOOK_CODE, on_pump, None, PUMP, PUMP)
deliver(uc, cpu)
cpu.timer_enable = True; cpu._stop_reason = ''
try: cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 300_000)
except UcError: pass
base_api, base_drv, base_layer, base_c = calls[API], calls[DRV], calls[LAYER], commits['n']
for i in range(3):
    deliver(uc, cpu)
    cpu.timer_enable = True; cpu._stop_reason = ''
    try: cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 400_000)
    except UcError: pass
    print('  第 %d 次投递后：api=%d drv=%d layer=%d commits=%d' %
          (i+1, calls[API], calls[DRV], calls[LAYER], commits['n']))
frames = 0
for d in cpu.router.devices:
    if hasattr(d,'frames'):
        d.finalize(); frames = len(d.frames)
        print('  DPU: 提交=%d 帧=%d 上传写=%d' % (d.commits, frames, d.hits))
        break
print('  增量：api+%d drv+%d layer+%d commits+%d' % (calls[API]-base_api, calls[DRV]-base_drv, calls[LAYER]-base_layer, commits['n']-base_c))
