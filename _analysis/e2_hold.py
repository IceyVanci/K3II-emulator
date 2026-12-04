
# -*- coding: utf-8 -*-
"""E-2：按住 S2、一直给 tick、每个 tick 都送一次按键中断，跑 500 万条 ——
系统会不会醒？（这是"按键能不能驱动 UI"的直接检验）"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
from k3ii.host.keypad import KeyPad

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
TB, ST = 0x409F8008, 0xF0
OBJ128 = 0x40A01808 + 127*0x20
DPU = 0x20800000
PERIOD = 200_000

cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
pad = KeyPad(cpu)
r8 = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
def dist():
    c = collections.Counter()
    for s in range(96):
        try: c[r8(TB+s*ST+0x3B)] += 1
        except Exception: break
    return dict(c)

# 按住 S2：低电平 = 按下
pad.set_level(0xD0002054, 0x02, 0)
cpu.timer_enable = False
cpu.irq_period = PERIOD
cpu.irq_number = cpu.timer_irq
cpu.irq_start = cpu.ins
dpu_writes = [0]
def on_w(u, access, address, size, value, user):
    if DPU <= address < DPU + 0x10000:
        dpu_writes[0] += 1
uc.hook_add(UC_HOOK_MEM_WRITE, on_w, 1, 0, DPU, DPU+0x10000)

print("起点: 状态分布 %s ; 句柄128位图=0x%08X" % (dist(), r32(OBJ128+0x1C)))
base_taken = cpu.irqs_taken
for k in range(25):
    target = ((cpu.ins // PERIOD) + 1) * PERIOD + 2
    cpu._stop_reason = ""
    cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=target)
    # 每个 tick 之后送一次 S2 中断
    cpu._stop_reason = ""
    cpu.irqs_raised += 1
    cpu._ic_pending(0xB0)
    cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 30_000)
    if k % 5 == 0:
        print("  周期 %2d ins=%9d 状态 %s 位图=0x%08X DPU写=%d"
              % (k, cpu.ins, dist(), r32(OBJ128+0x1C), dpu_writes[0]))
print()
print("最终: ins=%d 状态分布 %s" % (cpu.ins, dist()))
print("      句柄128位图=0x%08X  取走中断 %d 次  DPU 区写 %d 次"
      % (r32(OBJ128+0x1C), cpu.irqs_taken - base_taken, dpu_writes[0]))
