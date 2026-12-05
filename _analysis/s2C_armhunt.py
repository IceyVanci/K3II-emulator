# -*- coding: utf-8 -*-
# S2-C：暴力搜「谁 arm 那个字段」—— 逐个类（独立进程）强制调用它的 run 方法，
#        看有没有谁把 0x40BBDBC8（对象+0x18）或 0x40BBDBDC（+0x2C 标志）写掉。
import sys, os, json, argparse, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SP, UC_ARM_REG_LR,
                               UC_ARM_REG_R0, UC_ARM_REG_PC)
from k3ii.engine import snapshot as S
IMG = os.path.join(here, 'p0_image.bin')
SNAP = os.path.join(root, '_checkpoints', 'boot.k3s')
FIELD, FLAG = 0x40BBDBC8, 0x40BBDBDC
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
TB, ST = 0x409F8008, 0xF0
def u32(mu, a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return -1
ap = argparse.ArgumentParser()
ap.add_argument('--cls', type=int, required=True)
ap.add_argument('--limit', type=int, default=300000)
args = ap.parse_args()
rows = json.load(open(os.path.join(here, 'task_classes.json'), encoding='utf-8'))
if not (0 <= args.cls < len(rows)):
    print('RESULT cls=%d 越界' % args.cls); raise SystemExit(0)
r = rows[args.cls]
slot = r['slots'][0]
img = open(IMG, 'rb').read()
cpu, _ = S.restore(img, S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu; cpu.timer_enable = True
try: mu.mem_read(SCRATCH, 4)
except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, 'little'))
cpu._stop_reason = ''; cpu.resume(cpu.ins + 200_000)
obj = u32(mu, TB + slot * ST + 0x0C)
before = (u32(mu, FIELD), bytes(mu.mem_read(FLAG, 1))[0])
w = []
def on_w(u, a_, address, size, value, user):
    if len(w) < 8: w.append((u.reg_read(UC_ARM_REG_PC), address, value & 0xFFFFFFFF))
mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=FIELD, end=FIELD + 3)
mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=FLAG, end=FLAG + 3)
def hook0(u, a, sz, user):
    if a == SENT: u.emu_stop()
h = mu.hook_add(UC_HOOK_CODE, hook0)
c0 = mu.reg_read(UC_ARM_REG_CPSR); s0 = mu.reg_read(UC_ARM_REG_SP)
l0 = mu.reg_read(UC_ARM_REG_LR); p0 = mu.reg_read(UC_ARM_REG_PC)
cpu._pending_irq = None; cpu._irq_due = False; cpu._due_irq = None; cpu._wfi_resume = None
cpu.timer_enable = False
mu.reg_write(UC_ARM_REG_CPSR, (c0 & ~0x1F) | 0x13 | 0xC0)
mu.reg_write(UC_ARM_REG_LR, SENT); mu.reg_write(UC_ARM_REG_SP, SCRATCH + SCRATCH_SZ - 0x10)
mu.reg_write(UC_ARM_REG_R0, obj)
used = 0
err = ''
try:
    n0 = cpu.ins
    cpu.run(entry=int(r['run'], 16), max_ins=cpu.ins + args.limit)
    used = cpu.ins - n0
except UcError as e: err = str(e)[:24]
finally:
    mu.hook_del(h)
    mu.reg_write(UC_ARM_REG_CPSR, c0); mu.reg_write(UC_ARM_REG_SP, s0)
    mu.reg_write(UC_ARM_REG_LR, l0); mu.reg_write(UC_ARM_REG_PC, p0)
after = (u32(mu, FIELD), bytes(mu.mem_read(FLAG, 1))[0])
print('RESULT cls=%02d slot=%2d run=%s used=%d changed=%s before=%s after=%s writes=%s err=%s'
      % (args.cls, slot, r['run'], used, after != before,
         before, after, [('0x%08X' % pc, '0x%08X' % a, '0x%08X' % v) for pc, a, v in w], err))
