# -*- coding: utf-8 -*-
"""E-8c：先稳定（跑 20 万条把待处理中断走完），再唤醒指定任务。

上一版的坑：检查点正好处在「有中断待取」的状态，直接改 PC 调 make_ready 会被中断抢走。
"""
import sys, os, gc, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_R0)
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
MAKE_READY = 0x0213F008
SENT = 0x40BFF000
REGIDS = [UC_ARM_REG_R0 + i for i in range(13)] + [UC_ARM_REG_SP, UC_ARM_REG_LR]
data = open(IMG, "rb").read(); snap = S.read(SNAP)
STAB, RUN = 200_000, 1_000_000
LO = int(sys.argv[1]) if len(sys.argv) > 1 else 0
HI = int(sys.argv[2]) if len(sys.argv) > 2 else NSLOT

def z(a):
    if 0x20800000 <= a < 0x20830000: return "DPU"
    if 0x20000000 <= a < 0x20040000: return "DISP"
    if 0x20A00000 <= a < 0x20D00000: return "FB"
    if 0x30000000 <= a < 0x40000000: return "IO300"
    if 0xD0000000 <= a < 0xE0000000: return "IO_D00"
    if 0xF8000000 <= a < 0xFC000000: return "IO_F8"
    if 0xFFF00000 <= a < 0xFFFF0000: return "IO_FFF"
    if 0xC0000000 <= a < 0xC0010000: return "IPCU"
    return "其他"

t_all = time.time()
for slot in range(LO, HI):
    cpu = None
    try:
        cpu, _ = S.restore(data, snap, mode="strict", with_devices=True)
        mu = cpu.mu
        mu.mem_write(SENT, (0xEAFFFFFE).to_bytes(4, "little"))
        cpu.timer_enable = True
        cpu._stop_reason = ""
        cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + STAB)
        t = TB + slot*ST
        if int.from_bytes(bytes(mu.mem_read(t+0x3B,1)),"little") != 2:
            print("槽%2d 稳定后不是等待态，跳过" % slot, flush=True); continue
        saved = {r: mu.reg_read(r) for r in REGIDS}
        hit = [False]
        def trap(u, address, size, user):
            hit[0] = True; u.emu_stop()
        ht = mu.hook_add(UC_HOOK_CODE, trap, begin=SENT, end=SENT + 4)
        mu.reg_write(UC_ARM_REG_LR, SENT)
        mu.reg_write(UC_ARM_REG_R0, t)
        cpu._stop_reason = ""
        try: cpu.run(entry=MAKE_READY, max_ins=cpu.ins + 30000)
        except Exception: pass
        mu.hook_del(ht)
        for r, v in saved.items():
            try: mu.reg_write(r, v)
            except Exception: pass
        if not hit[0]:
            print("槽%2d make_ready 没返回 (PC=0x%08X stop=%s)"
                  % (slot, mu.reg_read(UC_ARM_REG_PC), cpu._stop_reason), flush=True); continue
        ready = int.from_bytes(bytes(mu.mem_read(t+0x3B,1)),"little")
        w = collections.Counter(); ad = collections.Counter()
        def on_w(u, access, address, size, value, user, ww=w, aa=ad):
            ww[z(address)] += 1; aa[address] += 1
        hw = mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
        cpu._stop_reason = ""
        try: cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + RUN)
        except Exception: cpu._stop_reason = "异常"
        mu.hook_del(hw)
        st = int.from_bytes(bytes(mu.mem_read(t+0x3B,1)),"little")
        print("槽%2d 唤醒后=0x%02X 终态=0x%02X stop=%-18s DPU=%d DISP=%d FB=%d %s 顶=%s t=%d (%.0fs)"
              % (slot, ready, st, cpu._stop_reason, w.get("DPU",0), w.get("DISP",0), w.get("FB",0),
                 dict(w.most_common(4)), ["0x%08X:%d" % x for x in ad.most_common(3)],
                 cpu.timer_ticks, time.time()-t_all), flush=True)
    except Exception as e:
        print("槽%2d 异常 %s" % (slot, str(e)[:70]), flush=True)
    finally:
        cpu = None; gc.collect()
