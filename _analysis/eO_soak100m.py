
# -*- coding: utf-8 -*-
"""E-18：稳健性 —— 开真定时器跑 1 亿条，看常驻内存是否稳定、有没有跑飞。"""
import sys, os, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
uc = cpu.mu
def rss():
    try:
        with open("/proc/self/status") as f:
            for line in f:
                if line.startswith("VmRSS"): return line.split()[1] + " kB"
    except Exception: pass
    try:
        import ctypes, ctypes.wintypes as w
        class PMC(ctypes.Structure):
            _fields_ = [("cb", w.DWORD), ("PageFaultCount", w.DWORD),
                        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
        pmc = PMC(); pmc.cb = ctypes.sizeof(PMC)
        ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(),
                                                 ctypes.byref(pmc), pmc.cb)
        return "%.0f MB" % (pmc.WorkingSetSize / 1048576.0)
    except Exception:
        return "?"
base = cpu.ins
t0 = time.time()
print("开始 ins=%d RSS=%s" % (base, rss()), flush=True)
for k in range(10):
    cpu._stop_reason = ""
    cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 10_000_000)
    print("  +%2d000万 ins=%d stop=%-18s pc=0x%08X RSS=%s %.1fs"
          % (k+1, cpu.ins, cpu._stop_reason, uc.reg_read(UC_ARM_REG_PC), rss(), time.time()-t0), flush=True)
    if cpu._stop_reason not in ("max-instructions", "idle-wfi"):
        break
print("结束 ins=%d 共 %d 条" % (cpu.ins, cpu.ins - base))
