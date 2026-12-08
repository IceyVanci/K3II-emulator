
# -*- coding: utf-8 -*-
"""m18_mem —— D 线（R18）：进程内存峰值与提交量，量化「LazyRam 一次 mmap 2 GiB」的代价。"""
import os, sys, ctypes, ctypes.wintypes as wt
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
os.chdir(ROOT); sys.path.insert(0, ROOT)

class PMC(ctypes.Structure):
    _fields_=[("cb",wt.DWORD),("PageFaultCount",wt.DWORD),
              ("PeakWorkingSetSize",ctypes.c_size_t),("WorkingSetSize",ctypes.c_size_t),
              ("QuotaPeakPagedPoolUsage",ctypes.c_size_t),("QuotaPagedPoolUsage",ctypes.c_size_t),
              ("QuotaPeakNonPagedPoolUsage",ctypes.c_size_t),("QuotaNonPagedPoolUsage",ctypes.c_size_t),
              ("PagefileUsage",ctypes.c_size_t),("PeakPagefileUsage",ctypes.c_size_t)]
try:
    _k32 = ctypes.windll.kernel32.K32GetProcessMemoryInfo
except AttributeError:
    _k32 = ctypes.windll.psapi.GetProcessMemoryInfo
_k32.argtypes = (wt.HANDLE, ctypes.POINTER(PMC), wt.DWORD)
_k32.restype = wt.BOOL
_hproc = ctypes.windll.kernel32.GetCurrentProcess()
def mem(tag):
    c=PMC(); c.cb=ctypes.sizeof(PMC)
    ok = _k32(_hproc, ctypes.byref(c), c.cb)
    if not ok:
        print("  %-26s 读取失败 (err=%d)" % (tag, ctypes.get_last_error()))
        return c
    print("  %-26s 工作集 %6.1f MiB（峰值 %6.1f）  提交 %6.1f MiB（峰值 %6.1f）"
          % (tag, c.WorkingSetSize/2**20, c.PeakWorkingSetSize/2**20,
             c.PagefileUsage/2**20, c.PeakPagefileUsage/2**20))
    return c

print("D 线：内存量化（Windows 进程计数器）")
mem("Python 刚启动")
import profiles
cpu,prof = profiles.build("P-resume")
mem("检查点恢复后")
from k3ii.host.display_bringup import DisplayBringup
br=DisplayBringup(cpu); res=br.bring_up()
mem("bring_up 之后")
from k3ii.host.fwtext import FirmwareText
ft=FirmwareText(cpu, stride=384, size=0x80000)
ft.draw("SHARPNESS", 0, 0, lines=1)
mem("固件渲染一页之后")
cpu._stop_reason=""
cpu.resume(cpu.ins + 5_000_000)
mem("再跑 5,000,000 条")
print()
print("结论要点：LazyRam 一次 mmap 0x80000000（2 GiB）是本进程提交量的主要来源；")
print("         若改成按需分块（例如 32 MiB/块），峰值提交可望从 GiB 级降到百 MiB 级。")
