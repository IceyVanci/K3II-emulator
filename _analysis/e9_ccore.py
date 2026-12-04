# -*- coding: utf-8 -*-
"""E-9：第二核 + 完整 DRAM 同步。

E-7 的缺陷：第二核实例只在构造时拷了一次宿主内存（A9 那时才 ins≈700,000），
之后只同步 64 KB 邮箱窗口。第二核读到的 DRAM 是 70 万条时的旧快照。
本版每次切片前把 0x40000000-0x40C00000 整窗同步过去，跑完再整窗同步回来。
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
MAIL_LO, MAIL_HI = 0xC0000000, 0xC0010000
DRAM_LO, DRAM_HI = 0x40000000, 0x40C00000
REL, RELVAL = 0xC0001FFC, 0xA55A5AA5
SLICE, MAX_SLICES, MIN_GAP = 40_000, 600, 1200

cpu = Cpu(data, mode="strict", with_devices=True)
cpu.timer_enable = True
st = {"core": None, "released": None, "booted": False, "slices": 0, "last": -10**9,
      "poll_total": 0, "poll_ok": 0, "dpu": 0, "pcs": [], "req": [], "reasons": collections.Counter(),
      "tail": collections.deque(maxlen=200)}

def sync_all(dir_out):
    core = st["core"]
    if dir_out:
        cpu.mu.mem_write(MAIL_LO, bytes(core.uc.mem_read(MAIL_LO, MAIL_HI - MAIL_LO)))
        cpu.mu.mem_write(DRAM_LO, bytes(core.uc.mem_read(DRAM_LO, DRAM_HI - DRAM_LO)))
    else:
        core.uc.mem_write(MAIL_LO, bytes(cpu.mu.mem_read(MAIL_LO, MAIL_HI - MAIL_LO)))
        core.uc.mem_write(DRAM_LO, bytes(cpu.mu.mem_read(DRAM_LO, DRAM_HI - DRAM_LO)))

def slice_core():
    core = st["core"]
    if core is None or st["slices"] >= MAX_SLICES: return
    if cpu.ins - st["last"] < MIN_GAP: return
    st["last"] = cpu.ins
    if not st["booted"]:
        core.reset(); st["booted"] = True
        print("   [启动] 第二核看到 0xC0001FFC = 0x%08X"
              % int.from_bytes(bytes(core.uc.mem_read(REL, 4)), "little"), flush=True)
    sync_all(False)
    st["slices"] += 1
    r = core.run(max_ins=SLICE, timeout_s=10.0)
    st["reasons"][r["reason"]] += 1
    sync_all(True)
    st["pcs"].append(r["pc"])
    if st["slices"] <= 15 or r["reason"] != "count":
        print("   [片 %3d] A9ins=%-11d core.pc=0x%08X %s svc=%s"
              % (st["slices"], cpu.ins, r["pc"], r["reason"], dict(list(r["svc"].items())[:4])), flush=True)

def on_w(u, a_, address, size, value, user):
    if address == REL and value == RELVAL and st["released"] is None:
        st["released"] = cpu.ins
        print("  ** A9 释放第二核 ins=%d **" % cpu.ins, flush=True)
        t0 = time.time(); st["core"] = SecondCore(cpu)
        print("     第二核实例建立 %.1fs" % (time.time()-t0), flush=True)
        return
    if 0xC0001F00 <= address < MAIL_HI:
        if len(st["req"]) < 30: st["req"].append((cpu.ins, address, value))
        slice_core()

def on_r(u, a_, address, size, value, user):
    if 0xC0001F00 <= address < MAIL_HI:
        if address == 0xC0001F50:
            st["poll_total"] += 1
            if int.from_bytes(bytes(u.mem_read(0xC0001F50, 4)), "little") != 0:
                st["poll_ok"] += 1
        slice_core()

def on_w2(u, a_, address, size, value, user):
    if 0x20800000 <= address < 0x20830000: st["dpu"] += 1

cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
cpu.mu.hook_add(UC_HOOK_MEM_READ, on_r)
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w2)

def dist(mu):
    c = collections.Counter()
    for s in range(NSLOT):
        try: c[int.from_bytes(bytes(mu.mem_read(TB+s*ST+0x3B, 1)), "little")] += 1
        except Exception: break
    return dict(sorted(c.items()))

t0 = time.time()
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print()
print("A9 ins=%d ticks=%d (%.0fs)" % (cpu.ins, cpu.timer_ticks, time.time()-t0))
print("切片=%d 核心累计=%s 停因=%s" % (st["slices"], st["core"].ins if st["core"] else None,
      dict(st["reasons"])))
print("轮询 0xC0001F50: %d 次，非 0 %d 次" % (st["poll_total"], st["poll_ok"]))
print("DPU=%d TCB=%s" % (st["dpu"], dist(cpu.mu)))
uart = ""
for d in cpu.router.devices:
    if hasattr(d, "get_text"): uart = d.get_text(); break
print("控制台=%r" % uart[:160])
print("核心 PC 序列（前 20）: %s" % ["0x%08X" % p for p in st["pcs"][:20]])
print("核心 PC 序列（后 5）: %s" % ["0x%08X" % p for p in st["pcs"][-5:]])
