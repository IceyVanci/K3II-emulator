# -*- coding: utf-8 -*-
"""E-7：修正 E-6 的时序错误后重跑。

E-6 的错：MEM_WRITE 钩子在「写入生效前」触发，我们在释放那一条上就同步+跑了第二核，
于是第二核读到 0xC0001FFC 还是 0xFFFFFFFF（不是 0xA55A5AA5），直接掉进
0x0202029C 的等待循环（等 0xFFFB0010 的 bit0），此后再也回不来。

修正：第一条释放写只登记；之后第一次邮箱访问时才 reset + 同步 + 开跑。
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
WIN_LO, WIN_HI = 0xC0000000, 0xC0010000
REL, RELVAL = 0xC0001FFC, 0xA55A5AA5
SLICE = 60_000
MAX_SLICES = 400
MIN_GAP = 1500

cpu = Cpu(data, mode="strict", with_devices=True)
cpu.timer_enable = True
st = {"core": None, "released": None, "booted": False, "slices": 0, "last": -10**9,
      "req": [], "poll_total": 0, "poll_ok": 0, "dpu": 0, "disp": 0,
      "first_pcs": [], "err": None, "reasons": collections.Counter()}

def sync_in(core, mu):
    core.uc.mem_write(WIN_LO, bytes(mu.mem_read(WIN_LO, WIN_HI - WIN_LO)))

def sync_out(core, mu):
    mu.mem_write(WIN_LO, bytes(core.uc.mem_read(WIN_LO, WIN_HI - WIN_LO)))

def slice_core():
    core = st["core"]
    if core is None: return
    if st["slices"] >= MAX_SLICES: return
    if cpu.ins - st["last"] < MIN_GAP: return
    st["last"] = cpu.ins
    if not st["booted"]:
        core.reset()
        sync_in(core, cpu.mu)
        magic = int.from_bytes(bytes(core.uc.mem_read(REL, 4)), "little")
        print("   [启动第二核] 它看到的 0xC0001FFC = 0x%08X (期望 0xA55A5AA5)" % magic, flush=True)
        st["booted"] = True
    else:
        sync_in(core, cpu.mu)
    st["slices"] += 1
    r = core.run(max_ins=SLICE, timeout_s=8.0)
    st["reasons"][r["reason"]] += 1
    if st["slices"] <= 20:
        print("   [切片 %3d] A9ins=%-11d core.pc=0x%08X %s svc=%s"
              % (st["slices"], cpu.ins, r["pc"], r["reason"], dict(list(r["svc"].items())[:3])), flush=True)
    st["first_pcs"].append(r["pc"])
    sync_out(core, cpu.mu)

def on_w(u, access, address, size, value, user):
    if address == REL and value == RELVAL and st["released"] is None:
        st["released"] = cpu.ins
        print("  ** A9 释放第二核 ins=%d pc=0x%08X **" % (cpu.ins, u.reg_read(UC_ARM_REG_PC)), flush=True)
        t0 = time.time()
        st["core"] = SecondCore(cpu)
        print("     第二核实例已建立 %.1fs" % (time.time()-t0), flush=True)
        return
    if 0xC0001F00 <= address < WIN_HI:
        if len(st["req"]) < 40:
            st["req"].append((cpu.ins, u.reg_read(UC_ARM_REG_PC), address, value))
        slice_core()

def on_r(u, access, address, size, value, user):
    if 0xC0001F00 <= address < WIN_HI:
        if address == 0xC0001F50:
            st["poll_total"] += 1
            if int.from_bytes(bytes(u.mem_read(0xC0001F50, 4)), "little") != 0:
                st["poll_ok"] += 1
        slice_core()

def on_w2(u, access, address, size, value, user):
    if 0x20800000 <= address < 0x20830000: st["dpu"] += 1
    elif 0x20000000 <= address < 0x20300000: st["disp"] += 1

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
print("释放=%s 切片=%d 核心累计=%s 停因=%s" % (st["released"], st["slices"],
      st["core"].ins if st["core"] else None, dict(st["reasons"])))
print("轮询 0xC0001F50 %d 次，非 0 的 %d 次" % (st["poll_total"], st["poll_ok"]))
print("DPU=%d 显示块=%d TCB=%s" % (st["dpu"], st["disp"], dist(cpu.mu)))
uart = ""
for d in cpu.router.devices:
    if hasattr(d, "get_text"): uart = d.get_text(); break
print("控制台=%r" % uart[:120])
print("核心 PC 序列（去重保留顺序）: %s" % list(dict.fromkeys("0x%08X" % p for p in st["first_pcs"]))[:20])
