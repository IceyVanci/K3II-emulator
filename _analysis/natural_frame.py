# -*- coding: utf-8 -*-
"""natural_frame：走**固件自己的** API 上电显示驱动，然后提交一帧并导出调试图。

为什么它比 dpu_demo.py 更接近真实：
  dpu_demo 直接 bl 到层上传函数 0x024F4D14（旁路）；
  本脚本走的是应用会走的那条链：
      init(api 0x024B6FE8) -> claim(api 0x024B73BC) -> setmode(0x024F320C, flag=1)
      -> claim -> setlayers(api 0x024B72B4 -> 0x024F3C20) -> drv_upload(0x024F41A8)
      -> layer_upload(0x024F4D14) -> 提交 0x2080001C -> 9 个上传窗口

怎么做到零补丁：不改进程里的任何固件字节；只在一个**真实任务上下文**（显示任务被事件 107/0x01 唤醒后、
pump 0x024F4ABC 第一次命中时）里以固件身份调用固件自己的函数；描述符用应用自己的那块（0x40B6280C），
仅把 +0x10 和宽高补成合法值（应用层本该填而从未填的那几个字段）。

前提：_checkpoints/boot.k3s（本机生成，不进 git）。
产物：_analysis/frame_natural.png

注意：单次运行后在解释器退出阶段可能报 unicorn 析构噪声（退出码 1），以打印结果与产物文件为准。
"""
# M6-A2：setmode 的第一参数（r0）就是 state+0x0C！改传 1 再重放上传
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
REPLAY_SP = SCRATCH + 0x7000
PUMP = 0x024F4ABC; INIT = 0x024B6FE8; CLAIM = 0x024B73BC; SETMODE = 0x024F320C; SETLAYERS = 0x024F3C20
DRV = 0x024F41A8; LAYER = 0x024F4D14; LO = DRV; HI = 0x024F4630
CAP = 0x4041E8D0; STATE = 0x4041E878; OBJ67_18 = 0x40BBDBC8; SIB = 0x40B62868
REGS = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4,
        UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9,
        UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR,
        UC_ARM_REG_PC, UC_ARM_REG_CPSR]
BUSY = {'v': False}; AT_STUB = {'v': False}; TRACE = []
def u32(uc, a):
    try: return int.from_bytes(bytes(uc.mem_read(a,4)),'little')
    except Exception: return None
def call_ctx(uc, cpu, fn, r0=0, r1=0, r2=0, r3=0, sp=None, limit=80_000):
    BUSY['v'] = True; AT_STUB['v'] = False
    saved = [uc.reg_read(r) for r in REGS]
    uc.reg_write(UC_ARM_REG_LR, STUB)
    uc.reg_write(UC_ARM_REG_R0, r0); uc.reg_write(UC_ARM_REG_R1, r1)
    uc.reg_write(UC_ARM_REG_R2, r2); uc.reg_write(UC_ARM_REG_R3, r3)
    if sp is not None: uc.reg_write(UC_ARM_REG_SP, sp)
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
uc.mem_write(REPLAY_SP, b''.join(struct.pack('<I', x) for x in [0x0090E900, 0x027957FC, 0x80499010, 0x0090E900, 0, 0, 0, 0]))
cpu.resume(cpu.ins + 200_000)
uc.mem_write(OBJ67_18, SIB.to_bytes(4,'little'))
def on_stub(u, a, size, user):
    if a == STUB:
        AT_STUB['v'] = True; u.emu_stop()
uc.hook_add(UC_HOOK_CODE, on_stub, None, STUB, STUB)
def on_code(u, a, size, user):
    if BUSY['v'] and len(TRACE) < 4000: TRACE.append(a)
uc.hook_add(UC_HOOK_CODE, on_code, None, LO, HI)
commits = {'n':0}; layerhits = {'n':0}
def on_layer(u, a, size, user): layerhits['n'] += 1
uc.hook_add(UC_HOOK_CODE, on_layer, None, LAYER, LAYER)
def hw(u, a, address, size, value, user):
    if address == 0x2080001C: commits['n'] += 1
uc.hook_add(UC_HOOK_MEM_WRITE, hw, None, 0x20800000, 0x2082FFFF)
done = {'v': False}
def st8(uc):
    return ' '.join('%08X' % (u32(uc, STATE + 4*i) or 0) for i in range(8))
def on_pump(u, addr, size, user):
    if BUSY['v'] or done['v']: return
    done['v'] = True
    print('  init %s' % call_ctx(u, cpu, INIT))
    print('  claim %s' % call_ctx(u, cpu, CLAIM))
    u.mem_write(MODEB, b''.join(struct.pack('<I', x) for x in [0,0,0,1280,720,0,0,1280,720]))
    r = call_ctx(u, cpu, SETMODE, 1, MODEB)
    print('  setmode(r0=1) %s 能力=%s/%s  state: %s' % (r, u32(u,CAP), u32(u,CAP+4), st8(u)))
    print('  claim2 %s' % call_ctx(u, cpu, CLAIM))
    u.mem_write(CFGB, build_cfg())
    r = call_ctx(u, cpu, SETLAYERS, CFGB, 0)
    print('  setlayers %s  state: %s' % (r, st8(u)))
    desc, triple = 0x40B6280C, 0x8044DED0
    tri = int.from_bytes(bytes(u.mem_read(triple, 4)), 'little')
    u.mem_write(tri + 8, (240).to_bytes(4,'little')); u.mem_write(tri + 0xC, (240).to_bytes(4,'little'))
    u.mem_write(desc + 0x10, (0).to_bytes(4,'little'))
    TRACE.clear()
    r = call_ctx(u, cpu, DRV, desc, triple, r2=2, r3=0x80499010, sp=REPLAY_SP)
    uniq = []
    for a in TRACE:
        if a not in uniq: uniq.append(a)
    print('  重放 drv_upload -> %s  追踪 %d 点，末尾 %s' % (r, len(TRACE), ' '.join('%08X'%a for a in TRACE[-6:])))
    print('  唯一 PC: %s' % ' '.join('%08X'%a for a in uniq))
    print('  layer_upload 命中=%d 提交=%d' % (layerhits['n'], commits['n']))
    png = os.path.join(here, 'frame_natural.png')
    jso = os.path.join(here, 'frame_natural.json')
    for d in cpu.router.devices:
        if hasattr(d, 'frames'):
            d.finalize()
            print('  DPU: 提交=%d 上传写=%d 展开写=%d 帧=%d' % (d.commits, d.hits, d.expand_writes, len(d.frames)))
            for w, c in d.window_counts(0).items():
                print('    窗口 %08X: %d 条' % (w if w else 0, c))
            if d.frames:
                d.dump_json(jso)
                ww, hh = d.render_png(0, png, scale=2)
                print('  已导出 %s (%d x %d) 与 %s' % (png, ww, hh, jso))
            break
uc.hook_add(UC_HOOK_CODE, on_pump, None, PUMP, PUMP)
deliver(uc, cpu)
cpu.timer_enable = True; cpu._stop_reason = ''
try: cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 200_000)
except UcError: pass
