# -*- coding: utf-8 -*-
"""E-6：把片内第二核（C-Core）接进启动流程 —— 最小「双核」模型。

依据（本轮实测）：
  * A9 在 ins=668,382 / pc=0x022EC3BC 往 0xC0001FFC 写 0xA55A5AA5 —— 这是**释放第二核**。
  * 之后 A9 在 ins=3,549,674 往 0xC0001F18..0x1C 写请求（0x1B,0x07,0x00,0x05,0x28），
    再反复读 0xC0001F50 共 67 次等响应 —— **从来没有响应**，因为我们没跑第二核。

本脚本的模型（诚实标注：这是"最小双核"模型，不是最终架构）：
  1. 看到释放写 -> 构造 SecondCore（独立实例 + 一次性拷贝宿主内存）
  2. A9 每次碰 0xC0001F00-0xC0001FFF（写或读）且距上次 >= 2000 条指令，
     就把 64 KB 邮箱窗口同步过去、让第二核跑一小段、再同步回来
  3. 观察：A9 的轮询是否成功、任务是否开始批量启动、DPU 是否出现写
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
SLICE = 50_000
MAX_SLICES = 250
MIN_GAP = 2000

cpu = Cpu(data, mode="strict", with_devices=True)
cpu.timer_enable = True
state = {"core": None, "last": -10**9, "slices": 0, "released": None,
         "req": [], "poll_ok": 0, "poll_total": 0, "dpu": 0, "disp": 0, "err": None}

def sync_in(core, mu):
    try:
        mu2 = core.uc
        mu2.mem_write(WIN_LO, bytes(mu.mem_read(WIN_LO, WIN_HI - WIN_LO)))
    except Exception as e:
        state["err"] = "sync_in:" + str(e)[:40]

def sync_out(core, mu):
    try:
        mu.mem_write(WIN_LO, bytes(core.uc.mem_read(WIN_LO, WIN_HI - WIN_LO)))
    except Exception as e:
        state["err"] = "sync_out:" + str(e)[:40]

def slice_core():
    core = state["core"]
    if core is None: return
    if state["slices"] >= MAX_SLICES: return
    if cpu.ins - state["last"] < MIN_GAP: return
    state["last"] = cpu.ins
    state["slices"] += 1
    sync_in(core, cpu.mu)
    r = core.run(max_ins=SLICE, timeout_s=5.0)
    sync_out(core, cpu.mu)
    if state["slices"] <= 12 or r["reason"] != "count":
        print("      [核心切片 %d] A9ins=%d core.pc=0x%08X reason=%s guard=%s svc=%s"
              % (state["slices"], cpu.ins, r["pc"], r["reason"], r["guard"],
                 dict(list(r["svc"].items())[:4])), flush=True)

def on_w(u, access, address, size, value, user):
    if address == REL and value == RELVAL:
        state["released"] = cpu.ins
        print("  ** A9 释放第二核：ins=%d pc=0x%08X **" % (cpu.ins, u.reg_read(UC_ARM_REG_PC)), flush=True)
        if state["core"] is None:
            t0 = time.time()
            state["core"] = SecondCore(cpu)
            state["core"].reset()
            print("     第二核实例已建立（拷贝宿主内存 %.1fs），entry=0x%08X sp=0x%08X"
                  % (time.time()-t0, state["core"].entry, state["core"].sp), flush=True)
    if 0xC0001F00 <= address < WIN_HI:
        if len(state["req"]) < 40:
            state["req"].append((cpu.ins, u.reg_read(UC_ARM_REG_PC), address, value))
        slice_core()

def on_r(u, access, address, size, value, user):
    if 0xC0001F00 <= address < WIN_HI:
        if address == 0xC0001F50:
            state["poll_total"] += 1
            v = int.from_bytes(bytes(u.mem_read(0xC0001F50, 4)), "little")
            if v != 0:
                state["poll_ok"] += 1
        slice_core()

def on_w2(u, access, address, size, value, user):
    if 0x20800000 <= address < 0x20830000: state["dpu"] += 1
    elif 0x20000000 <= address < 0x20300000: state["disp"] += 1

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
print("A9 跑到 ins=%d ticks=%d (%.0fs) stop=%s" % (cpu.ins, cpu.timer_ticks, time.time()-t0, cpu._stop_reason))
print("释放时刻 = %s" % state["released"])
print("核心切片 = %d 次   核心累计 ins = %s" % (state["slices"],
      state["core"].ins if state["core"] else None))
print("0xC0001F50 轮询 %d 次，其中读到非 0 的 %d 次" % (state["poll_total"], state["poll_ok"]))
print("DPU 写 = %d   显示块写 = %d" % (state["dpu"], state["disp"]))
print("TCB 分布 = %s" % dist(cpu.mu))
print("错误 = %s" % state["err"])
uart = ""
for d in cpu.router.devices:
    if hasattr(d, "get_text"): uart = d.get_text(); break
print("控制台 = %r" % uart[:120])
print()
print("== A9 对邮箱区的写（前 40 条）==")
for ins, pc, a, v in state["req"]:
    print("   ins=%-12d pc=0x%08X [0x%08X] = 0x%08X" % (ins, pc, a, v))
