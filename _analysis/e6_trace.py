
# -*- coding: utf-8 -*-
"""E-6：make-ready 之后任务到底跑了哪几条指令？它又为什么立刻回去等？"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
from k3ii.host.probe import GuestCall

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
TB, ST = 0x409F8008, 0xF0
SLOT = 77
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
r32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
r8  = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
T = TB + SLOT*ST
print("唤醒前: 状态=%d 等待对象=0x%08X 返回码槽=0x%08X" % (r8(T+0x3B), r32(T+0x4C), r32(T+0x50)))
gc = GuestCall(cpu)
trace = []
def hook(u, address, size, user):
    if len(trace) < 400:
        trace.append(address)
h = uc.hook_add(UC_HOOK_CODE, hook)
cpu._stop_reason = ""
gc.call(0x0213F068, [T, 0xFFCE0000], 300_000, restore_sp=0x409F7FF8)
cpu._stop_reason = ""
cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 200_000)
uc.hook_del(h)
print("唤醒后: 状态=%d 等待对象=0x%08X 返回码槽=0x%08X 槽内值=0x%08X"
      % (r8(T+0x3B), r32(T+0x4C), r32(T+0x50), r32(r32(T+0x50)) if r32(T+0x50) else 0))
print()
print("执行足迹（共 %d 条）:" % len(trace))
print("  " + " ".join("%08X" % a for a in trace[:60]))
print()
# 足迹里是否进入了任务体
BODY = 0x0255FF30
print("进入任务体 0x%08X 次数: %d" % (BODY, sum(1 for a in trace if a == BODY)))
print("进入 S2 读取 0x0256083C 次数: %d" % sum(1 for a in trace if a == 0x0256083C))
print("足迹前 8 个不同 PC: %s" % " ".join("%08X" % a for a in list(dict.fromkeys(trace))[:8]))
