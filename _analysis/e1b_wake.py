# -*- coding: utf-8 -*-
"""E-1b：逐个把阻塞任务叫醒，看它碰什么硬件（修好 make_ready 返回陷阱）。

修的问题：上一版把 LR 设成 0x3F7FF000 后让它继续跑，等于从那块 SRAM 里执行垃圾。
现在在陷阱地址装一条代码钩子，命中就 emu_stop，并把整组寄存器原样恢复。
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP,
                               UC_ARM_REG_CPSR, UC_ARM_REG_R0)
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
MAKE_READY = 0x0213F008
SENTINEL = 0x3F7FF000
data = open(IMG, "rb").read(); snap = S.read(SNAP)
RUN_INS = 800_000
REGIDS = list(range(0, 13)) + [UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_CPSR]

def z(a):
    if 0x20800000 <= a < 0x20830000: return "DPU"
    if 0x20000000 <= a < 0x20040000: return "DISP"
    if 0x20A00000 <= a < 0x20D00000: return "FB"
    if 0x30000000 <= a < 0x40000000: return "IO300"
    if 0xD0000000 <= a < 0xE0000000: return "IO_D000"
    if 0xF8000000 <= a < 0xFC000000: return "IO_F8"
    if 0xFFF00000 <= a < 0xFFFF0000: return "IO_FFF"
    if 0x40000000 <= a < 0x48000000: return "DDR"
    if 0x3F000000 <= a < 0x41000000: return "SRAM"
    if 0x02000000 <= a < 0x03000000: return "IMG"
    if 0xE0000000 <= a < 0xE1000000: return "ITCM?"
    return "other"

def r8(mu, a): return int.from_bytes(bytes(mu.mem_read(a, 1)), "little")

results = []
t_all = time.time()
for slot in range(NSLOT):
    cpu, _ = S.restore(data, snap, mode="strict", with_devices=True)
    mu = cpu.mu
    t = TB + slot*ST
    if r8(mu, t+0x3B) != 2:
        continue
    st0 = r8(mu, t+0x3B)
    saved = {r: mu.reg_read(r) for r in REGIDS}
    stop = [False]
    def trap(u, address, size, user):
        stop[0] = True
        u.emu_stop()
    ht = mu.hook_add(UC_HOOK_CODE, trap, begin=SENTINEL, end=SENTINEL + 4)
    mu.reg_write(UC_ARM_REG_LR, SENTINEL)
    mu.reg_write(UC_ARM_REG_R0, t)
    cpu._stop_reason = ""
    ok = True
    try:
        cpu.run(entry=MAKE_READY, max_ins=cpu.ins + 4000)
    except Exception as e:
        ok = False
    mu.hook_del(ht)
    trapped = stop[0]
    for r, v in saved.items():
        try: mu.reg_write(r, v)
        except Exception: pass
    if not trapped:
        results.append((slot, st0, -1, "make_ready 没返回", None, None, None))
        print("槽%2d make_ready 没返回（ok=%s）" % (slot, ok), flush=True); continue
    st1 = r8(mu, t+0x3B)
    writes = collections.Counter(); addrs = collections.Counter()
    def on_w(u, access, address, size, value, user, w=writes, ad=addrs):
        w[z(address)] += 1; ad[address] += 1
    hw = mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    cpu.timer_enable = True
    cpu._stop_reason = ""
    try:
        cpu.run(entry=saved[UC_ARM_REG_PC], max_ins=cpu.ins + RUN_INS)
    except Exception as e:
        cpu._stop_reason = "异常"
    mu.hook_del(hw)
    st2 = r8(mu, t+0x3B)
    uart = ""
    for d in cpu.router.devices:
        if hasattr(d, "get_text"): uart = d.get_text(); break
    results.append((slot, st0, st1, cpu._stop_reason, st2, writes, (addrs.most_common(3), uart, cpu.timer_ticks)))
    print("槽%2d 0x%02X->0x%02X 跑后=0x%02X stop=%-22s %s ticks=%d 控制台=%r (%.0fs)"
          % (slot, st0, st1, st2, cpu._stop_reason, dict(writes.most_common(5)),
             cpu.timer_ticks, uart[:24], time.time()-t_all), flush=True)

print()
print("== 碰过 DPU / 显示 / 帧缓冲 的任务 ==")
for row in results:
    slot, st0, st1, reason, st2, w, extra = row
    if w and (w.get("DPU") or w.get("DISP") or w.get("FB")):
        print("  槽%2d DPU=%d DISP=%d FB=%d 顶=%s 控制台长度=%d"
              % (slot, w.get("DPU",0), w.get("DISP",0), w.get("FB",0),
                 ["0x%08X:%d" % x for x in extra[0]], len(extra[1])))
print("总用时 %.0fs" % (time.time()-t_all))
