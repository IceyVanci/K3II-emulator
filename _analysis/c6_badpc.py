# -*- coding: utf-8 -*-
"""C-6：第二核最后停在 0xE12FFF2C —— 这个值在镜像/DRAM 里是哪儿的？
顺便找出它跳过去之前的那条指令。
"""
import sys, os, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
BASE = 0x02000000
pat = struct.pack("<I", 0xE12FFF2C)
offs, i = [], data.find(pat)
while i != -1:
    offs.append(BASE + i); i = data.find(pat, i + 1)
print("镜像里 0xE12FFF2C 出现 %d 处: %s" % (len(offs), ["0x%08X" % a for a in offs[:10]]))

WIN = (0xC0000000, 0xC0010000); DRAM = (0x40000000, 0x40C00000)
cpu = Cpu(data, mode="strict", with_devices=True); cpu.timer_enable = True
cpu._stop_reason = ""; cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1]-WIN[0])))
core.uc.mem_write(DRAM[0], bytes(cpu.mu.mem_read(DRAM[0], DRAM[1]-DRAM[0])))
# 跑，直到 PC 不落在任何合法代码区
bad = None
prev_pc = [None]
for step in range(1, 900):
    p = core.pc
    r = core.run(max_ins=1000, timeout_s=8.0)
    pc = r["pc"]
    ok = (0 <= pc < 0x00010000) or (0x00100000 <= pc < 0x00200000) or \
         (0x01000000 <= pc < 0x01100000) or (0x02000000 <= pc < 0x0300F000) or \
         (0x40000000 <= pc < 0x40C00000) or (0xC0000000 <= pc < 0xC0010000)
    if not ok or r["reason"] != "count":
        bad = (step, pc, r["reason"], r["guard"]); break
print("异常点: %s（约 %d 条）" % (bad, (bad[0] if bad else 0) * 1000))
if bad:
    tgt = bad[1]
    print("目标 PC = 0x%08X" % tgt)
    try:
        print("   该地址内容(4 字节): 0x%08X" % int.from_bytes(bytes(core.uc.mem_read(tgt, 4)), "little"))
    except Exception as e:
        print("   读不到: %s" % e)
# 重新跑一次，抓最后 20 条 PC
core2 = SecondCore(cpu); core2.reset()
core2.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1]-WIN[0])))
core2.uc.mem_write(DRAM[0], bytes(cpu.mu.mem_read(DRAM[0], DRAM[1]-DRAM[0])))
ring = collections.deque(maxlen=40)
def on_c(u, address, size, user): ring.append(address)
core2.uc.hook_add(UC_HOOK_CODE, on_c, begin=0, end=0xFFFFFFFF)
for step in range(1, 900):
    r = core2.run(max_ins=1000, timeout_s=8.0)
    pc = r["pc"]
    ok = (0 <= pc < 0x00010000) or (0x00100000 <= pc < 0x00200000) or \
         (0x01000000 <= pc < 0x01100000) or (0x02000000 <= pc < 0x0300F000) or \
         (0x40000000 <= pc < 0x40C00000) or (0xC0000000 <= pc < 0xC0010000)
    if not ok or r["reason"] != "count": break
print("最后 40 条 PC:")
for pc in ring: print("   0x%08X" % pc)
