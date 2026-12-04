# -*- coding: utf-8 -*-
"""E-10：假设检验 —— 给第二核那三组控制寄存器的 bit31 补「自动完成」语义，
        看它能不能走到回应 A9 邮箱那一步。

模型（**这是按固件行为反推的模型，不是数据手册**）：
  * 写 0xCB000000 / 0x30020000 / 0x30030000 的 bit31 后，硬件立刻把它当「已完成」清掉；
  * 写 0xFFFB0000+0x00 之后，把 +0x10 的 bit0 置 1（释放/就绪）。
实现：写钩子只登记；在控制块代码区（0x020B51D8-0x020B5260）的下一条指令钩子里补写。
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ, UC_HOOK_CODE
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
MAIL_LO, MAIL_HI = 0xC0000000, 0xC0010000
DRAM_LO, DRAM_HI = 0x40000000, 0x40C00000
REL, RELVAL = 0xC0001FFC, 0xA55A5AA5
CTRL = (0xCB000000, 0x30020000, 0x30030000)
DSP = 0xFFFB0000
SLICE, MAX_SLICES, MIN_GAP = 40_000, 600, 1200

cpu = Cpu(data, mode="strict", with_devices=True)
cpu.timer_enable = True
st = {"core": None, "released": None, "booted": False, "slices": 0, "last": -10**9,
      "poll_total": 0, "poll_ok": 0, "poll_vals": [], "dpu": 0, "pcs": [],
      "reasons": collections.Counter(), "fixups": collections.Counter()}

def sync(dir_out):
    core = st["core"]
    if dir_out:
        cpu.mu.mem_write(MAIL_LO, bytes(core.uc.mem_read(MAIL_LO, MAIL_HI-MAIL_LO)))
        cpu.mu.mem_write(DRAM_LO, bytes(core.uc.mem_read(DRAM_LO, DRAM_HI-DRAM_LO)))
    else:
        core.uc.mem_write(MAIL_LO, bytes(cpu.mu.mem_read(MAIL_LO, MAIL_HI-MAIL_LO)))
        core.uc.mem_write(DRAM_LO, bytes(cpu.mu.mem_read(DRAM_LO, DRAM_HI-DRAM_LO)))

def install_core_hooks(core):
    uc = core.uc
    pending = []
    def on_w(u, access, address, size, value, user):
        pending.append((address, value & 0xFFFFFFFF))
    def on_c(u, address, size, user):
        if not pending: return
        for a, v in pending:
            if a in CTRL:
                if v & 0x80000000:
                    u.mem_write(a, (v & 0x7FFFFFFF).to_bytes(4, "little"))
                    st["fixups"]["bit31 自动清零"] += 1
            elif a == DSP:
                cur = int.from_bytes(bytes(u.mem_read(a, 4)), "little")
                u.mem_write(DSP + 0x10, (1).to_bytes(4, "little"))
                st["fixups"]["FFFB0010 bit0 置位"] += 1
        pending.clear()
    uc.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=0xCB000000, end=0x30031000)
    uc.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=0xFFFB0000, end=0xFFFB1000)
    uc.hook_add(UC_HOOK_CODE, on_c, begin=0x020B51D8, end=0x020B5260)

def slice_core():
    core = st["core"]
    if core is None or st["slices"] >= MAX_SLICES: return
    if cpu.ins - st["last"] < MIN_GAP: return
    st["last"] = cpu.ins
    if not st["booted"]:
        core.reset(); st["booted"] = True
    sync(False)
    st["slices"] += 1
    r = core.run(max_ins=SLICE, timeout_s=10.0)
    st["reasons"][r["reason"]] += 1
    sync(True)
    st["pcs"].append(r["pc"])
    if st["slices"] <= 12 or r["reason"] != "count":
        print("   [片 %3d] A9ins=%-11d core.pc=0x%08X %s svc=%s 修正=%s"
              % (st["slices"], cpu.ins, r["pc"], r["reason"],
                 dict(list(r["svc"].items())[:3]), dict(st["fixups"])), flush=True)

def on_w(u, a_, address, size, value, user):
    if address == REL and value == RELVAL and st["released"] is None:
        st["released"] = cpu.ins
        st["core"] = SecondCore(cpu)
        install_core_hooks(st["core"])
        print("  ** A9 释放第二核 ins=%d，已装控制块修正钩子 **" % cpu.ins, flush=True)
        return
    if 0xC0001F00 <= address < MAIL_HI: slice_core()

def on_r(u, a_, address, size, value, user):
    if 0xC0001F00 <= address < MAIL_HI:
        if address == 0xC0001F50:
            st["poll_total"] += 1
            v = int.from_bytes(bytes(u.mem_read(0xC0001F50, 4)), "little")
            if v != 0:
                st["poll_ok"] += 1
                if len(st["poll_vals"]) < 10: st["poll_vals"].append((cpu.ins, v))
        slice_core()

def on_w2(u, a_, address, size, value, user):
    if 0x20800000 <= address < 0x20830000: st["dpu"] += 1

cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
cpu.mu.hook_add(UC_HOOK_MEM_READ, on_r)
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w2)

def dist(mu):
    c = collections.Counter()
    for s in range(NSLOT):
        try: c[int.from_bytes(bytes(mu.mem_read(TB+s*ST+0x3B,1)),"little")] += 1
        except Exception: break
    return dict(sorted(c.items()))

t0 = time.time()
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print()
print("A9 ins=%d ticks=%d (%.0fs) stop=%s" % (cpu.ins, cpu.timer_ticks, time.time()-t0, cpu._stop_reason))
print("切片=%d 核心累计=%s 停因=%s" % (st["slices"], st["core"].ins if st["core"] else None, dict(st["reasons"])))
print("控制块修正计数: %s" % dict(st["fixups"]))
print("轮询 0xC0001F50: %d 次，非 0 %d 次 %s" % (st["poll_total"], st["poll_ok"], st["poll_vals"]))
print("DPU 写=%d TCB=%s" % (st["dpu"], dist(cpu.mu)))
uart = ""
for d in cpu.router.devices:
    if hasattr(d, "get_text"): uart = d.get_text(); break
print("控制台=%r" % uart[:120])
print("核心 PC 序列（前 12）: %s" % ["0x%08X" % p for p in st["pcs"][:12]])
