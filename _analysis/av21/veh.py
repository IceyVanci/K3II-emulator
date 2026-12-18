"""VEH probe: capture first-chance Windows exceptions with RIP and fault info.
Only records; returns EXCEPTION_CONTINUE_SEARCH so native handling proceeds."""
import ctypes
import os
import struct
import sys
from ctypes import Structure, POINTER, c_void_p, c_uint64, c_uint32, c_long

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


class EXCEPTION_RECORD64(Structure):
    _fields_ = [
        ("ExceptionCode", c_uint32),
        ("ExceptionFlags", c_uint32),
        ("ExceptionRecord", c_void_p),
        ("ExceptionAddress", c_void_p),
        ("NumberParameters", c_uint32),
        ("ExceptionInformation", c_uint64 * 15),
    ]


class EXCEPTION_POINTERS(Structure):
    _fields_ = [("ExceptionRecord", POINTER(EXCEPTION_RECORD64)),
                ("ContextRecord", c_void_p)]


HANDLER = ctypes.WINFUNCTYPE(c_long, POINTER(EXCEPTION_POINTERS))
kernel32.AddVectoredExceptionHandler.argtypes = [c_uint32, c_void_p]
kernel32.AddVectoredExceptionHandler.restype = c_void_p
kernel32.RemoveVectoredExceptionHandler.argtypes = [c_void_p]
kernel32.RemoveVectoredExceptionHandler.restype = c_uint32
kernel32.GetModuleHandleExW.argtypes = [c_uint32, c_void_p, POINTER(c_void_p)]
kernel32.GetModuleHandleExW.restype = ctypes.c_int
kernel32.GetModuleFileNameW.argtypes = [c_void_p, ctypes.c_wchar_p, c_uint32]
kernel32.GetModuleFileNameW.restype = c_uint32

GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS = 0x00000004
GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT = 0x00000002


class MBI(Structure):
    _fields_ = [
        ("BaseAddress", c_uint64),
        ("AllocationBase", c_uint64),
        ("AllocationProtect", c_uint32),
        ("PartitionId", c_uint32),
        ("RegionSize", c_uint64),
        ("State", c_uint32),
        ("Protect", c_uint32),
        ("Type", c_uint32),
        ("_pad", c_uint32),
    ]


kernel32.VirtualQuery.argtypes = [c_void_p, POINTER(MBI), ctypes.c_size_t]
kernel32.VirtualQuery.restype = ctypes.c_size_t

STATE = {0x1000: "COMMIT", 0x2000: "RESERVE", 0x10000: "FREE"}
PROT = {0: "NOACCESS", 1: "R", 2: "RW", 4: "W", 8: "X", 0x10: "EXEC", 0x20: "EXEC_READ", 0x40: "EXEC_RW", 0x80: "EXEC_WC"}


def vq(addr):
    m = MBI()
    r = kernel32.VirtualQuery(c_void_p(addr), ctypes.byref(m), ctypes.sizeof(m))
    if not r:
        return "VQ-fail err=%d" % ctypes.get_last_error()
    return "base=0x%x allocbase=0x%x size=0x%x state=%s allocprot=0x%x prot=0x%x type=0x%x" % (
        m.BaseAddress, m.AllocationBase, m.RegionSize, STATE.get(m.State, hex(m.State)),
        m.AllocationProtect, m.Protect, m.Type)


def vq_short(addr):
    m = MBI()
    r = kernel32.VirtualQuery(c_void_p(addr), ctypes.byref(m), ctypes.sizeof(m))
    if not r:
        return "VQ-fail"
    return "base=0x%x size=0x%x state=%s allocprot=0x%x prot=0x%x" % (
        m.BaseAddress, m.RegionSize, STATE.get(m.State, hex(m.State)), m.AllocationProtect, m.Protect)

RECORDS = []
DETAILS = []
ACTIVE = [False]

REGS = (("rax", 0x78), ("rcx", 0x80), ("rdx", 0x88), ("rbx", 0x90), ("rsp", 0x98),
        ("rbp", 0xA0), ("rsi", 0xA8), ("rdi", 0xB0), ("r8", 0xB8), ("r9", 0xC0),
        ("r10", 0xC8), ("r11", 0xD0), ("r12", 0xD8), ("r13", 0xE0), ("r14", 0xE8),
        ("r15", 0xF0), ("rip", 0xF8))


@HANDLER
def _handler(ep):
    try:
        rec = ep.contents.ExceptionRecord.contents
        ctx = ep.contents.ContextRecord
        regs = tuple((n, ctypes.c_uint64.from_address(ctx + off).value) for n, off in REGS)
        rsp = dict(regs)["rsp"]
        rip = dict(regs)["rip"]
        n = rec.NumberParameters
        params = tuple(rec.ExceptionInformation[i] for i in range(min(n, 2)))
        RECORDS.append((int(rec.ExceptionCode), int(rip or 0), int(rec.ExceptionAddress or 0), params, rsp, bool(ACTIVE[0])))
        try:
            stack = struct.unpack("<96Q", ctypes.string_at(rsp, 96 * 8))
        except Exception as e2:
            stack = ("stack-error", repr(e2))
        fa = params[1] if len(params) > 1 else 0
        try:
            vq_now = vq_short(fa) if fa else ""
        except Exception as e3:
            vq_now = "vq-error " + repr(e3)
        try:
            pyf = []
            f = sys._getframe(0)
            while f is not None and len(pyf) < 10:
                pyf.append("%s:%d:%s" % (os.path.basename(f.f_code.co_filename), f.f_lineno, f.f_code.co_name))
                f = f.f_back
        except Exception as e4:
            pyf = ["pyframe-error", repr(e4)]
        DETAILS.append({"code": int(rec.ExceptionCode), "rip": int(rip or 0), "eaddr": int(rec.ExceptionAddress or 0), "params": params, "regs": dict(regs), "stack": stack, "vq_at_fault": vq_now, "pyframes": pyf})
    except Exception as e:
        try:
            RECORDS.append(("handler-error", repr(e)))
        except Exception:
            pass
    return 0  # EXCEPTION_CONTINUE_SEARCH


class VehProbe:
    def __init__(self):
        self.handle = None

    def __enter__(self):
        RECORDS.clear()
        DETAILS.clear()
        ACTIVE[0] = True
        self.handle = kernel32.AddVectoredExceptionHandler(1, _handler)
        return self

    def __exit__(self, *a):
        ACTIVE[0] = False
        if self.handle:
            kernel32.RemoveVectoredExceptionHandler(self.handle)
            self.handle = None
        return False


def module_for(addr):
    """Return (path, base, rva) for an address via GetModuleHandleExW(FROM_ADDRESS)."""
    h = c_void_p()
    flags = GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT
    ok = kernel32.GetModuleHandleExW(flags, c_void_p(addr), ctypes.byref(h))
    if not ok or not h.value:
        return (None, None, None)
    buf = ctypes.create_unicode_buffer(1024)
    kernel32.GetModuleFileNameW(h.value, buf, 1024)
    base = int(h.value)
    return (buf.value, base, addr - base)


def summarize(records=None):
    """Group records as (code, module+rva, access, fault address) -> count."""
    recs = RECORDS if records is None else records
    d = {}
    for r in recs:
        if len(r) < 5:
            key = ("bad",) + tuple(str(x) for x in r)
            d[key] = d.get(key, 0) + 1
            continue
        code, rip, eaddr, params, rsp, active = r
        path, base, rva = module_for(rip)
        mod = path.rsplit(chr(92), 1)[-1] if path else "?"
        access = {0: "read", 1: "write", 8: "execute"}.get(params[0], str(params[0])) if params else "-"
        faddr = params[1] if len(params) > 1 else 0
        key = (hex(code), (mod + "+0x%x" % rva) if rva is not None else "?", access, "0x%x" % faddr)
        d[key] = d.get(key, 0) + 1
    return d


def report(records=None, label=""):
    recs = RECORDS if records is None else records
    print("=== %s: %d exception records" % (label, len(recs)))
    for k, v in sorted(summarize(recs).items(), key=lambda kv: -kv[1]):
        print("  %4d  %s" % (v, " | ".join(k)))


def stack_in_module(d, mod="unicorn.dll"):
    """Stack qwords that fall inside the module containing RIP: list of (slot, rva, func_entry)."""
    path, base, rva = module_for(d["rip"])
    out = []
    if base is None or not isinstance(d.get("stack"), tuple) or (d["stack"] and isinstance(d["stack"][0], str)):
        return out
    for i, w in enumerate(d["stack"]):
        if base <= w < base + 0x1000000:
            out.append((i, w - base, func_entry_for(w - base)))
    return out

def details():
    for d in DETAILS:
        print("  code=%s rip=0x%x eaddr=0x%x params=%s" % (hex(d["code"]), d["rip"], d["eaddr"], d["params"]))
        print("    " + " ".join("%s=0x%x" % (k, v) for k, v in d["regs"].items()))
        print("    stack-in-unicorn: " + ", ".join("[%d] +0x%x(fn 0x%x)" % (i, r, f) for i, r, f in stack_in_module(d)))

_PDATA = None

def func_entry_for(rva):
    """Map an RVA in unicorn.dll to its .pdata RUNTIME_FUNCTION begin RVA (0 if none)."""
    global _PDATA
    if _PDATA is None:
        import pefile
        pe = pefile.PE(r"C:\Users\16454\AppData\Local\Programs\Python\Python313\Lib\site-packages\unicorn\lib\unicorn.dll", fast_load=True)
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXCEPTION"]])
        _PDATA = [(f.struct.BeginAddress, f.struct.EndAddress) for f in (getattr(pe, "DIRECTORY_ENTRY_EXCEPTION", None) or [])]
    lo, hi = 0, len(_PDATA)
    while lo < hi:
        mid = (lo + hi) // 2
        b, e = _PDATA[mid]
        if rva < b:
            hi = mid
        elif rva >= e:
            lo = mid + 1
        else:
            return b
    return 0


if __name__ == "__main__":
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
    with VehProbe():
        u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        u.mem_map(0x02000000, 0x1000)
    report(label="bare Uc + mem_map(0x2000000,0x1000)")
    details()
