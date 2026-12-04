
# -*- coding: utf-8 -*-
"""内存诊断：到底是哪一步把常驻内存撑起来的？"""
import sys, os, ctypes, ctypes.wintypes as W
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))

class PMC(ctypes.Structure):
    _fields_ = [("cb", W.DWORD), ("PageFaultCount", W.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

def rss():
    p = PMC(); p.cb = ctypes.sizeof(p)
    ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(),
                                             ctypes.byref(p), p.cb)
    return "%d MB (峰值 %d MB)" % (p.WorkingSetSize // 1048576, p.PeakWorkingSetSize // 1048576)

from k3ii.engine import snapshot as S
from k3ii.engine.dualcore import SecondCore
IMG = os.path.join(here, "p0_image.bin")
CK = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")

print("起手: %s" % rss())
img = open(IMG, "rb").read()
print("读镜像 %d 字节后: %s" % (len(img), rss()))
cpu, _ = S.restore(img, S.read(CK), mode="strict", with_devices=True)
print("restore 后: %s" % rss())
uc = cpu.mu
print("映射区 %d 个" % len(list(uc.mem_regions())))

cpu._stop_reason = ""
cpu.run(max_ins=cpu.ins + 50_000)
print("A9 再跑 5 万条后: %s" % rss())

core = SecondCore(cpu, entry=0x02020100, sp=0xC0008000, cpsr=0x13 | 0xC0)
print("SecondCore 建好（含 2 块 SRAM 映射）后: %s" % rss())
u32 = lambda a: int.from_bytes(bytes(uc.mem_read(a,4)),"little")
for rnd in range(6):
    r = core.run(50_000)
    print("  C-Core 轮 %d pc=0x%08X %-9s guard=%s journal=%d filled=%d 后: %s"
          % (rnd, r["pc"], r["reason"],
             ("0x%08X" % r["guard_at"]) if r["guard_at"] else "-",
             len(cpu.journal), len(cpu.filled), rss()))
    if r["reason"] != "count":
        print("   停因 %s err=%s" % (r["reason"], (r["error"] or "")[:60]))
        break
core.close()
