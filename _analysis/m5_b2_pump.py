# -*- coding: utf-8 -*-
# M5-B2：pump 0x024F4ABC 的结构探查（字面量 / 静态结构 / 第一轮爆发的真实目标）
import sys, os, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
def lit(a):
    o = a - BASE
    return int.from_bytes(img[o:o+4],'little')
print('--- 字面量 ---')
for name, addr in (('r5 base  0x24F4ADC', 0x024F3BB0),
                    ('dpureg   0x24F4B44', 0x024F3C00),
                    ('table    0x24F4B60', 0x024F3BF0),
                    ('g6       0x24F4AC4', 0x024F3A98)):
    print('  %-18s @%08X = %08X' % (name, addr, lit(addr)))
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.arm_const import *
from k3ii.engine import snapshot as S
IMG = os.path.join(here,'p0_image.bin'); SNAP = os.path.join(root,'_checkpoints','boot.k3s')
SENT = 0x40BFF000; SCRATCH, SCRATCH_SZ = 0x0F000000, 0x10000
OBJ67_18 = 0x40BBDBC8; SIB = 0x40B62868
img2 = open(IMG,'rb').read()
cpu,_ = S.restore(img2, S.read(SNAP), mode='strict', with_devices=True)
mu = cpu.mu; cpu.timer_enable = True
try: mu.mem_read(SCRATCH,4)
except Exception: mu.mem_map(SCRATCH, SCRATCH_SZ)
mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4,'little'))
cpu._stop_reason=''; cpu.resume(cpu.ins + 200_000)
mu.mem_write(OBJ67_18, SIB.to_bytes(4,'little'))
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
R5 = 0x4041E878
print('--- 静态结构 0x4041E878 起 20 个字 ---')
vals = [int.from_bytes(bytes(mu.mem_read(R5+i*4,4)),'little') for i in range(20)]
for i in range(0,20,4):
    print('  +%02X: %s' % (i*4, '  '.join('%08X'%v for v in vals[i:i+4])))
entry = {'n':0}
burst = []
pump_w = collections.Counter()
def on_kick(uc,a,sz,user):
    entry['n'] += 1
def on_w(uc,a,address,size,value,user):
    if 0x20000000 <= address < 0x20900000 and len(burst) < 60:
        burst.append((uc.reg_read(UC_ARM_REG_PC), address, size, value & 0xFFFFFFFF))
    if R5 <= address < R5+0x60:
        pump_w[(uc.reg_read(UC_ARM_REG_PC), address-R5)] += 1
mu.hook_add(UC_HOOK_CODE, on_kick, None, 0x024F4BC0, 0x024F4BC0)
mu.hook_add(UC_HOOK_MEM_WRITE, on_w, None, 0x20000000, 0x208FFFFF)
cpu.timer_enable=True; cpu._stop_reason=''
try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins+600_000)
except UcError as e: print('UcError', e)
print('--- kick 命中 %d 次 ---' % entry['n'])
print('--- 第一轮对 0x20xxxxxx 的写 (%d) ---' % len(burst))
for pc,addr,sz,val in burst:
    print('   pc=%08X %08X size=%d <= %08X' % (pc,addr,sz,val))
print('--- 对 pump 结构 (0x4041E878..0x4041E8D7) 的写 ---')
for (pc,off),n in sorted(pump_w.items(), key=lambda kv: kv[0][1]):
    print('   pc=%08X +%02X n=%d' % (pc,off,n))
