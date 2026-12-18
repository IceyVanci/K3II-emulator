"""Minimal reproducer: which unicorn calls raise first-chance AVs, with details."""
import ctypes
import sys
import time

import veh

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_CPU_ARM_CORTEX_A9, UC_ARM_REG_R0, UC_ARM_REG_PC

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


class MBI(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_uint64),
        ("AllocationBase", ctypes.c_uint64),
        ("AllocationProtect", ctypes.c_uint32),
        ("PartitionId", ctypes.c_uint32),
        ("RegionSize", ctypes.c_uint64),
        ("State", ctypes.c_uint32),
        ("Protect", ctypes.c_uint32),
        ("Type", ctypes.c_uint32),
        ("_pad", ctypes.c_uint32),
    ]


kernel32.VirtualQuery.argtypes = [ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
kernel32.VirtualQuery.restype = ctypes.c_size_t

STATE = {0x1000: "COMMIT", 0x2000: "RESERVE", 0x10000: "FREE"}
PROT = {0: "NOACCESS", 1: "R", 2: "RW", 4: "W", 8: "X", 0x10: "EXEC", 0x20: "EXEC_READ", 0x40: "EXEC_RW", 0x80: "EXEC_WC"}


def vq(addr):
    m = MBI()
    r = kernel32.VirtualQuery(ctypes.c_void_p(addr), ctypes.byref(m), ctypes.sizeof(m))
    if not r:
        return "VQ-fail err=%d" % ctypes.get_last_error()
    return "base=0x%x allocbase=0x%x size=0x%x state=%s allocprot=0x%x prot=0x%x type=0x%x" % (
        m.BaseAddress, m.AllocationBase, m.RegionSize, STATE.get(m.State, hex(m.State)),
        m.AllocationProtect, m.Protect, m.Type)


def show(label, recs=None):
    veh.report(records=recs, label=label)
    for d in veh.DETAILS:
        r = d["regs"]
        fa = d["params"][1] if len(d["params"]) > 1 else 0
        print("    rip=0x%x r10=0x%x r11=0x%x rdx=0x%x rsi=0x%x r9=0x%x r15=0x%x" % (
            r["rip"], r["r10"], r["r11"], r["rdx"], r["rsi"], r["r9"], r["r15"]))
        print("    at-fault VQ: " + d.get("vq_at_fault", ""))
        print("    pyframes: " + " <- ".join(d.get("pyframes", [])[:8]))
        print("    fault 0x%x after -> %s" % (fa, vq(fa)))
        print("    r10   0x%x -> %s" % (r["r10"], vq(r["r10"])))
        print("    stack-in-unicorn: " + ", ".join("[%d] +0x%x(fn 0x%x)" % (i, rv, f) for i, rv, f in veh.stack_in_module(d)))


def case_uc_only():
    recs = []
    with veh.VehProbe():
        r0 = len(veh.RECORDS)
        u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        recs = list(veh.RECORDS[r0:])
        print("after Uc(): total records=%d" % len(veh.RECORDS))
        r1 = len(veh.RECORDS)
        u.mem_map(0x02000000, 0x1000)
        print("after mem_map: new records=%d" % (len(veh.RECORDS) - r1))
        r2 = len(veh.RECORDS)
        u.mem_map(0x03000000, 0x1000)
        print("after 2nd mem_map: new records=%d" % (len(veh.RECORDS) - r2))
        r3 = len(veh.RECORDS)
        u.mem_map(0x04000000, 0x4000)
        print("after 3rd mem_map(0x4000): new records=%d" % (len(veh.RECORDS) - r3))
        r4 = len(veh.RECORDS)
        u.mem_write(0x02000000, bytes.fromhex("01 00 a0 e3 1e ff 2f e1"))
        print("after mem_write: new records=%d" % (len(veh.RECORDS) - r4))
        r5 = len(veh.RECORDS)
        u.emu_start(0x02000000, 0, 0, 2)
        print("after emu_start(count=2): new records=%d r0=0x%x" % (len(veh.RECORDS) - r5, u.reg_read(UC_ARM_REG_R0)))
        r6 = len(veh.RECORDS)
        u.emu_start(0x02000000, 0, 0, 2)
        print("after emu_start 2nd: new records=%d" % (len(veh.RECORDS) - r6))
    show("case_uc_only")


def case_a9():
    with veh.VehProbe():
        u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        print("after Uc(): %d" % len(veh.RECORDS))
        u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9)
        print("after ctl_set_cpu_model: %d" % len(veh.RECORDS))
        n = len(veh.RECORDS)
        u.mem_map(0x02000000, 0x1000)
        print("after mem_map: +%d" % (len(veh.RECORDS) - n))
        n = len(veh.RECORDS)
        u.mem_write(0x02000000, bytes.fromhex("01 00 a0 e3 1e ff 2f e1"))
        u.emu_start(0x02000000, 0, 0, 2)
        print("after emu_start: +%d r0=0x%x" % (len(veh.RECORDS) - n, u.reg_read(UC_ARM_REG_R0)))
        n = len(veh.RECORDS)
        u.emu_start(0x02000000, 0, 0, 2)
        print("after emu_start2: +%d" % (len(veh.RECORDS) - n))
    show("case_a9")


def case_repeat():
    counts = []
    for i in range(5):
        with veh.VehProbe():
            u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
            a = len(veh.RECORDS)
            u.mem_map(0x02000000, 0x1000)
            b = len(veh.RECORDS)
            u.mem_write(0x02000000, bytes.fromhex("01 00 a0 e3 1e ff 2f e1"))
            u.emu_start(0x02000000, 0, 0, 2)
            c = len(veh.RECORDS)
            counts.append((a, b - a, c - b))
    print("per-Uc (after create, mem_map, emu_start):", counts)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    print("START", time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    if which in ("all", "uc"):
        case_uc_only()
    if which in ("all", "a9"):
        case_a9()
    if which in ("all", "repeat"):
        case_repeat()
    print("END", time.strftime("%Y-%m-%dT%H:%M:%S%z"))
