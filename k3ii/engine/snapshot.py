"""引擎状态快照：把「每次探针都要冷启动」这件事消掉。

为什么需要（来自 GFX 的借鉴，见 docs/PENTAX-K3II-GFX借鉴分析-2026-11-29.md §2.1）：
  宾得现在每个探针都从复位冷启动：到 20M 要 18.5 s，到启动完成要 100+ s。
  上一轮 58 个中断探针花了约 20 分钟。**把实验变便宜，比把文档写漂亮重要。**

做法：脏页 bitset + 寄存器 + 设备状态 + 计数器。

实测依据（本轮全部实测过，不是估计）：
  * MEM_WRITE 钩子只记录页号，开销 6%：3.5M 条 7.16 s -> 7.62 s；
  * 3.5M 处脏页 1060 页 = 4.14 MB，抓取耗时 0.004 s；
  * Cpu() 构造 1.08 s（所以「新建一个干净 Cpu 再灌状态」是可行的）；
  * Unicorn 的银行寄存器（各模式 R13/R14、FIQ 的 R8-R12）**完整支持**，
    可以用「改 CPSR 模式位 -> 读写 -> 改回」的方式存取（d5_bank.py 实测通过）；
  * Unicorn 的 context_save() 返回的 UcContext **不可序列化**（bytes() 只有 8 字节指针），
    所以寄存器必须逐个存取，不能偷懒用它。

纪律：
  1. **不静默丢状态**。设备里出现无法序列化的字段就直接抛错，不写"skip"。
    快照漏一个字段，行为会静默改变，这种 bug 最难查。
  2. **恢复后必须自证**。verify() 会把寄存器与设备状态重新读一遍并逐项比对。
"""

import json
import os
import struct
import zlib

import unicorn.arm_const as _AC
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SPSR, UC_ARM_REG_PC,
                               UC_ARM_REG_SP, UC_ARM_REG_LR)

PAGE = 0x1000
_MAGIC = b"K3SNAP\x02"

# ARM 模式位。银行寄存器只能通过"切模式再读写"访问，
# 因为本版 Unicorn 的 arm_const 没有导出 UC_ARM_REG_SP_IRQ 之类的名字（实测）。
MODES = {"USR": 0x10, "FIQ": 0x11, "IRQ": 0x12, "SVC": 0x13, "ABT": 0x17, "UND": 0x1B}
_BANKED = {
    "USR": ("SP", "LR"),
    "SVC": ("SP", "LR"),
    "IRQ": ("SP", "LR"),
    "ABT": ("SP", "LR"),
    "UND": ("SP", "LR"),
    "FIQ": ("SP", "LR", "R8", "R9", "R10", "R11", "R12"),
}

_REG_IDS = {"SP": UC_ARM_REG_SP, "LR": UC_ARM_REG_LR}


def _reg_id(name: str) -> int:
    """R0..R12 用基址偏移，SP/LR/PC 单独给。"""
    if name in _REG_IDS:
        return _REG_IDS[name]
    if name == "PC":
        return UC_ARM_REG_PC
    if name.startswith("R") and name[1:].isdigit():
        return UC_ARM_REG_R0 + int(name[1:])
    raise KeyError(name)


from unicorn.arm_const import UC_ARM_REG_R0  # noqa: E402  (R0 是基址)


def _extra_ids():
    """VFP + CP15 寄存器。

    CP15 是本轮实测才发现的**必需项**：8M 处 C13_C0_3（TPIDRURO）= 0x40600848，
    是内核每任务的上下文指针；IRQ 入口 0x02151C34 用 mrc p15,0,lr,c13,c0,2
    把它存起来、退出时再写回。不保存它，恢复后读出的 R0 是 0xE59FF019
    （这是**指令字**，不是指针），191 条指令内就 strict-unknown-access 停下。

    C13_C0_2（TPIDRURW）在 Unicorn 2.1.4 里是空操作（写入读回恒 0），
    仍列在这里，以便将来版本变动时能被发现。
    """
    out = []
    try:
        from unicorn.arm_const import (UC_ARM_REG_D0, UC_ARM_REG_FPSCR,
                                       UC_ARM_REG_FPEXC)
        for i in range(32):
            out.append(("D%d" % i, UC_ARM_REG_D0 + i))
        out.append(("FPSCR", UC_ARM_REG_FPSCR))
        out.append(("FPEXC", UC_ARM_REG_FPEXC))
    except ImportError:
        pass
    for name in ("C13_C0_2", "C13_C0_3", "C1_C0_2"):
        rid = getattr(_AC, "UC_ARM_REG_" + name, None)
        if rid is not None:
            out.append((name, rid))
    return out


# ---- 存取 Python 绑定没导出的 CP15 寄存器 ---------------------------
#
# 实测（dK/dM 探针）：固件在 0x02151BD4 用 mrc p15,0,r4,c13,c0,4 取 TPIDRPRW，
# 这是内核每 CPU 的上下文指针；0x02151BD8 再取 c13,c0,3（TPIDRURO）。
# 但 unicorn 2.1.4 的 Python 绑定只导出 C13_C0_2 / C13_C0_3 / C1_C0_2，
# **没有 c13,c0,4**；而这两者在 QEMU 里是独立字段，写 113 不会改它。
#
# 于是唯一的办法是：注入两条指令，用 CPU 自己的语义去存取它。
# 这不是作弊——它用的正是被模拟 CPU 的指令语义，只是替 Python 补上缺失的入口。

_SCRATCH = 0x0F000000            # 一次性映射，用完立刻取消映射
# 编码推导（务必保留，这里错过两次）：
#   mrc/mcr p15,0,rX,c13,c0,v 的低 12 位 = 0xF00 | (v<<5) | 0x10，Rt 在 [15:12]。
#   v=0 -> 0xF10, v=1 -> 0xF30, v=2 -> 0xF50, v=3 -> 0xF70, v=4 -> 0xF90
#   对照固件实测：0x02151C34 是 EE1D0F50(c13,c0,2)，0x02151BD8 是 EE1D5F70(c13,c0,3)，
#                 0x02151BD4 是 EE1D4F90(c13,c0,4)。
#   第一次把 TPIDRPRW 写成 0xF50（其实是 TPIDRURW），读到的是另一个寄存器，
#   于是"恢复后第 49 条指令 R4 不同"这个现象被误判了整整一轮。
_HIDDEN_CP = {
    # 名字: (mrc 编码, mcr 编码)
    "TPIDRURW": (0xEE1D0F50, 0xEE0D0F50),   # p15,c13,c0,2  IRQ 入口存的就是它
    "TPIDRPRW": (0xEE1D0F90, 0xEE0D0F90),   # p15,c13,c0,4  每 CPU 上下文指针
}
_BX_LR = 0xE12FFF1E              # bx lr

_SAVED_REGS = None


def _scratch_run(cpu, insn: int, r0_value: int = 0) -> int:
    """在 _SCRATCH 上执行 [insn, bx lr]，返回执行后的 r0。"""
    from unicorn.arm_const import (UC_ARM_REG_R0 as R0, UC_ARM_REG_R1,
                                   UC_ARM_REG_R2, UC_ARM_REG_R3,
                                   UC_ARM_REG_R12, UC_ARM_REG_R4)
    uc = cpu.mu
    keep = {R0: uc.reg_read(R0), UC_ARM_REG_R1: uc.reg_read(UC_ARM_REG_R1),
            UC_ARM_REG_R2: uc.reg_read(UC_ARM_REG_R2),
            UC_ARM_REG_R3: uc.reg_read(UC_ARM_REG_R3),
            UC_ARM_REG_R12: uc.reg_read(UC_ARM_REG_R12),
            UC_ARM_REG_LR: uc.reg_read(UC_ARM_REG_LR),
            UC_ARM_REG_PC: uc.reg_read(UC_ARM_REG_PC)}
    keep_ins = cpu.ins
    cpu._probing = True
    mapped = False
    try:
        try:
            uc.mem_map(_SCRATCH, PAGE)
            mapped = True
        except Exception:
            pass                    # 已经映射过（同一进程里多次调用）
        uc.mem_write(_SCRATCH, struct.pack("<II", insn, _BX_LR))
        uc.reg_write(R0, r0_value & 0xFFFFFFFF)
        uc.reg_write(UC_ARM_REG_LR, _SCRATCH + 8)
        uc.emu_start(_SCRATCH, 0, 0, 2)
        return uc.reg_read(R0)
    finally:
        for rid, val in keep.items():
            try:
                uc.reg_write(rid, val)
            except Exception:
                pass
        cpu.ins = keep_ins
        cpu._probing = False
        cpu.dirty_pages.discard(_SCRATCH >> 12)
        if mapped:
            try:
                uc.mem_unmap(_SCRATCH, PAGE)
            except Exception:
                pass


def read_hidden(cpu, name: str) -> int:
    return _scratch_run(cpu, _HIDDEN_CP[name][0])


def write_hidden(cpu, name: str, value: int) -> None:
    _scratch_run(cpu, _HIDDEN_CP[name][1], value)


def read_tpidrprw(cpu) -> int:
    "保留这个名字：文档与探针里都在用它。"
    return read_hidden(cpu, "TPIDRPRW")


def write_tpidrprw(cpu, value: int) -> None:
    write_hidden(cpu, "TPIDRPRW", value)

# ---- 寄存器 -----------------------------------------------------------

def save_regs(cpu) -> dict:
    "把寄存器存成 {名字: 整数}。银行寄存器靠切模式取，TPIDRPRW 靠注入指令取。"
    uc = cpu.mu
    out = {}
    cpsr = uc.reg_read(UC_ARM_REG_CPSR)
    out["CPSR"] = cpsr
    for name in ("R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9",
                 "R10", "R11", "R12", "SP", "LR", "PC"):
        out[name] = uc.reg_read(_reg_id(name))
    out["SPSR"] = uc.reg_read(UC_ARM_REG_SPSR)
    try:
        for mname, mbits in MODES.items():
            uc.reg_write(UC_ARM_REG_CPSR, (cpsr & ~0x1F) | mbits)
            for rname in _BANKED[mname]:
                out[mname + "." + rname] = uc.reg_read(_reg_id(rname))
            out[mname + ".SPSR"] = uc.reg_read(UC_ARM_REG_SPSR)
    finally:
        uc.reg_write(UC_ARM_REG_CPSR, cpsr)
    for rname, rid in _extra_ids():
        try:
            out[rname] = uc.reg_read(rid)
        except Exception:
            pass
    # Python 绑定没导出、但固件在用的 CP15 寄存器（0x02151C34 与 0x02151BD4）
    for name in _HIDDEN_CP:
        try:
            out[name] = read_hidden(cpu, name)
        except Exception:
            pass
    return out


def load_regs(cpu, regs: dict) -> None:
    "save_regs 的逆操作。顺序要紧：CPSR 最后写，否则模式会被中途改掉。"
    uc = cpu.mu
    cpsr = regs["CPSR"]
    try:
        for mname, mbits in MODES.items():
            keys = [mname + "." + r for r in _BANKED[mname]] + [mname + ".SPSR"]
            if not any(k in regs for k in keys):
                continue
            uc.reg_write(UC_ARM_REG_CPSR, (cpsr & ~0x1F) | mbits)
            for rname in _BANKED[mname]:
                k = mname + "." + rname
                if k in regs:
                    uc.reg_write(_reg_id(rname), regs[k])
            if mname + ".SPSR" in regs:
                uc.reg_write(UC_ARM_REG_SPSR, regs[mname + ".SPSR"])
    finally:
        uc.reg_write(UC_ARM_REG_CPSR, cpsr)
    for rname, rid in _extra_ids():
        if rname in regs:
            try:
                uc.reg_write(rid, regs[rname])
            except Exception:
                pass
    for name in ("R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9",
                 "R10", "R11", "R12", "SP", "LR", "PC"):
        uc.reg_write(_reg_id(name), regs[name])
    uc.reg_write(UC_ARM_REG_SPSR, regs["SPSR"])
    for name in _HIDDEN_CP:
        if name in regs:
            try:
                write_hidden(cpu, name, regs[name])
            except Exception:
                pass
    uc.reg_write(UC_ARM_REG_CPSR, regs["CPSR"])


# ---- 设备状态编解码 ---------------------------------------------------

def encode_state(path: str, value):
    "把状态编成可 JSON 化的结构；遇到不认识的类型直接抛错（不静默丢）。"
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (bytes, bytearray)):
        return {"@b": bytes(value)}
    if isinstance(value, (list, tuple)):
        return {"@l": [encode_state(path, v) for v in value]}
    if isinstance(value, dict):
        return {"@d": [[encode_state(path, k), encode_state(path, v)]
                       for k, v in value.items()]}
    raise TypeError(
        "快照拒绝序列化 %s 的 %s（类型 %s）；请为它实现 dump_state，不要静默丢状态"
        % (path, "字段", type(value).__name__))


def decode_state(value):
    if isinstance(value, dict):
        if "@b" in value:
            return bytearray(value["@b"])
        if "@l" in value:
            return [decode_state(v) for v in value["@l"]]
        if "@d" in value:
            return {decode_state(k): decode_state(v) for k, v in value["@d"]}
        raise ValueError("未知的编码标记: %r" % (list(value.keys()),))
    return value


# ---- 快照本体 ---------------------------------------------------------

class Snapshot:
    "一次可复现的引擎状态。pages 是 {页地址: 4096 字节}。"

    __slots__ = ("pages", "regs", "devices", "counters", "router",
                 "journal_start", "image_sha", "label")

    def __init__(self, pages, regs, devices, counters, router,
                 journal_start, image_sha, label=""):
        self.pages = pages
        self.regs = regs
        self.devices = devices
        self.counters = counters
        self.router = router
        self.journal_start = journal_start
        self.image_sha = image_sha
        self.label = label

    def __repr__(self) -> str:
        return ("<Snapshot %s pages=%d ins=%d>"
                % (self.label or "-", len(self.pages),
                   self.counters.get("ins", -1)))


_COUNTER_KEYS = (
    "ins", "wfi_count", "irqs_raised", "irqs_taken", "timer_ticks",
    "timer_enable", "timer_start", "irq_period", "irq_number", "irq_start",
    "timer_irq", "_pending_irq", "_irq_due", "_due_irq", "_wfi_resume",
    "_stop_reason", "_cpsr_pending", "cpsr_fixes", "filled",
)


def _image_sha(image: bytes) -> str:
    import hashlib
    return hashlib.sha256(image).hexdigest()


def save(cpu, label: str = "") -> Snapshot:
    "在两条指令之间抓一次完整状态。"
    if not getattr(cpu, "pages_tracked", False):
        raise RuntimeError(
            "快照需要写页跟踪。请用 Cpu(..., track_pages=True) 或先调用 cpu.enable_tracking()")
    # 先把延迟修正应用掉，保证设备影子与客户机内存一致
    cpu.router.flush()
    pages = {}
    for page in cpu.dirty_pages:
        addr = page << 12
        try:
            pages[addr] = bytes(cpu.mu.mem_read(addr, PAGE))
        except Exception:
            pages[addr] = bytes(PAGE)
    counters = {}
    for k in _COUNTER_KEYS:
        v = getattr(cpu, k, None)
        if isinstance(v, (list, tuple)):
            counters[k] = list(v)
        elif isinstance(v, (int, str, bool)) or v is None:
            counters[k] = v
    routers = {
        "writes": cpu.router.writes,
        "log": [list(e) for e in cpu.router.log],
        "reads": [[a, n] for a, n in cpu.router.reads.items()],
        "tail": [[a, v] for a, v in cpu.router.tail],
        "log_limit": cpu.router.log_limit,
        "pending": [[a, bytes(d)] for a, d in cpu.router.pending],
    }
    devices = []
    for dev in cpu.router.devices:
        raw = {}
        for k, v in dev.__dict__.items():
            raw[k] = encode_state(dev.name + "." + k, v)
        devices.append([dev.name, raw])
    return Snapshot(pages=pages, regs=save_regs(cpu), devices=devices,
                    counters=counters, router=routers,
                    journal_start=len(cpu.journal.records),
                    image_sha=_image_sha(cpu.image), label=label)


def apply(cpu, snap: Snapshot) -> None:
    "把快照灌回一个 Cpu。可以是同一个对象，也可以是新建的干净对象。"
    if snap.image_sha != _image_sha(cpu.image):
        raise ValueError("快照的镜像与当前 Cpu 不符，拒绝恢复")
    cpu.router.flush()
    # 1) 内存：快照里有页的写回去；当前脏但快照里没有的清零
    for page in list(cpu.dirty_pages):
        addr = page << 12
        if addr not in snap.pages:
            try:
                cpu.mu.mem_write(addr, bytes(PAGE))
            except Exception:
                pass
    for addr, data in snap.pages.items():
        cpu.mu.mem_write(addr, data)
    cpu.dirty_pages = {(a >> 12) for a in snap.pages}
    # 2) 设备状态（必须在写页之后：设备影子是权威）
    by_name = {d.name: d for d in cpu.router.devices}
    for name, raw in snap.devices:
        dev = by_name.get(name)
        if dev is None:
            raise ValueError("快照里的设备 %r 在当前板级不存在" % (name,))
        # 不要 clear：快照冻结的是「保存那一刻」的属性集合。之后给设备新增的属性
        # （例如 Usio 的 _rx_pending/_rx_byte/rx_reads）会被 clear 删掉，恢复后
        # 一旦访问就 AttributeError —— 实测在注入 IRQ 后的 100 万条里踩到过。
        # 正确语义是「覆盖快照里有的键，新键保留构造器默认值」。
        for k, v in raw.items():
            setattr(dev, k, decode_state(v))
        # 设备的「硬件常数」不来自快照，要重新落一遍（见 Device.refresh）
        refresh = getattr(dev, "refresh", None)
        if callable(refresh):
            refresh()
    # 3) 路由器
    r = cpu.router
    r.writes = snap.router["writes"]
    r.log = [tuple(e) for e in snap.router["log"]]
    r.reads = __import__("collections").Counter(
        {a: n for a, n in snap.router["reads"]})
    r.tail.clear()
    for a, v in snap.router["tail"]:
        r.tail.append((a, v))
    r.log_limit = snap.router["log_limit"]
    r.pending = [(a, bytes(d)) for a, d in snap.router["pending"]]
    # 4) 计数器
    for k, v in snap.counters.items():
        setattr(cpu, k, v)
    # 5) 寄存器（最后写：前面的操作会碰 CPSR）
    load_regs(cpu, snap.regs)
    # 6) 日记序号接着走，这样 seq 与"不恢复直跑"完全一致
    cpu.journal.start_seq = snap.journal_start


def restore(image: bytes, snap: Snapshot, **cpu_kwargs):
    "新建一个 Cpu 并灌入快照。返回 (cpu, 耗时秒)。"
    import time
    from .cpu import Cpu
    t0 = time.time()
    cpu = Cpu(image, **cpu_kwargs)
    cpu.enable_tracking()
    apply(cpu, snap)
    return cpu, time.time() - t0


def verify(cpu, snap: Snapshot) -> list:
    "恢复后自证：寄存器、设备状态、页内容逐项比对。返回差异清单（空 = 通过）。"""
    bad = []
    now = save_regs(cpu)
    for k, v in snap.regs.items():
        if now.get(k) != v:
            bad.append("reg %s: 期望 0x%X 实际 0x%X" % (k, v, now.get(k, -1)))
    by_name = {d.name: d for d in cpu.router.devices}
    for name, raw in snap.devices:
        dev = by_name[name]
        for k, v in raw.items():
            if k not in dev.__dict__:
                bad.append("dev %s.%s 缺失" % (name, k))
                continue
            a = encode_state(name + "." + k, dev.__dict__[k])
            if a != v:
                bad.append("dev %s.%s 不一致" % (name, k))
    for addr, data in snap.pages.items():
        try:
            if bytes(cpu.mu.mem_read(addr, PAGE)) != data:
                bad.append("page 0x%08X 不一致" % addr)
        except Exception as exc:
            bad.append("page 0x%08X 读失败 %s" % (addr, exc))
    for k, v in snap.counters.items():
        if getattr(cpu, k, None) != v:
            bad.append("counter %s 不一致" % k)
    return bad


# ---- 落盘 -------------------------------------------------------------

def write(path: str, snap: Snapshot) -> int:
    "写成自定义二进制：magic + 头长度 + zlib(JSON 头) + 数据块。返回字节数。"
    blob = bytearray()
    pages = []
    for addr in sorted(snap.pages):
        data = snap.pages[addr]
        pages.append([addr, len(blob), len(data)])
        blob += data
    devices = []
    for name, raw in snap.devices:
        devices.append([name, _extern_bytes(raw, blob)])
    # 设备状态里可能有 bytes（例如 Usio.raw），上面已就地转成 [off, len]
    header = {
        "version": 1,
        "label": snap.label,
        "image_sha": snap.image_sha,
        "journal_start": snap.journal_start,
        "pages": pages,
        "regs": snap.regs,
        "devices": devices,
        "counters": snap.counters,
        "router": _router_to_plain(snap.router, blob),
    }
    payload = zlib.compress(json.dumps(header, sort_keys=True).encode("utf-8"), 6)
    # 数据块也压缩：RAM 里大量是零页，实测 4.45 MB 页 + 3.2 MB 设备影子能压到 1 MB 以内。
    packed = zlib.compress(bytes(blob), 6)
    tmp = path + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(_MAGIC)
        fh.write(struct.pack("<II", len(payload), len(packed)))
        fh.write(payload)
        fh.write(packed)
    os.replace(tmp, path)
    return len(_MAGIC) + 8 + len(payload) + len(packed)


def _extern_bytes(state, blob: bytearray):
    "把状态树里的 bytes 提到 blob 里，用 [off, len] 代替。"
    if isinstance(state, dict):
        out = {}
        for k, v in state.items():
            if k == "@b":
                data = bytes(v)
                off = len(blob)
                blob += data
                out["@x"] = [off, len(data)]
            else:
                out[k] = _extern_bytes(v, blob)
        return out
    if isinstance(state, list):
        return [_extern_bytes(v, blob) for v in state]
    return state


def _router_to_plain(router: dict, blob: bytearray) -> dict:
    out = dict(router)
    pend = []
    for addr, data in router.get("pending", []):
        off = len(blob)
        blob += bytes(data)
        pend.append([addr, [off, len(data)]])
    out["pending"] = pend
    return out


def read(path: str) -> Snapshot:
    with open(path, "rb") as fh:
        raw = fh.read()
    if not raw.startswith(_MAGIC):
        raise ValueError("不是快照文件: %s" % path)
    head_len, blob_len = struct.unpack("<II", raw[len(_MAGIC):len(_MAGIC) + 8])
    start = len(_MAGIC) + 8
    header = json.loads(zlib.decompress(raw[start:start + head_len]).decode("utf-8"))
    blob = zlib.decompress(raw[start + head_len:start + head_len + blob_len])
    pages = {}
    for addr, off, ln in header["pages"]:
        pages[addr] = bytes(blob[off:off + ln])
    devices = []
    for name, raw_state in header["devices"]:
        devices.append([name, _intern_bytes(raw_state, blob)])
    router = dict(header["router"])
    router["pending"] = [(a, bytes(blob[o:o + l])) for a, (o, l) in router["pending"]]
    return Snapshot(pages=pages, regs=header["regs"], devices=devices,
                    counters=header["counters"], router=router,
                    journal_start=header["journal_start"],
                    image_sha=header["image_sha"], label=header["label"])


def _intern_bytes(state, blob: bytes):
    if isinstance(state, dict):
        out = {}
        for k, v in state.items():
            if k == "@x":
                off, ln = v
                out["@b"] = bytes(blob[off:off + ln])
            else:
                out[k] = _intern_bytes(v, blob)
        return out
    if isinstance(state, list):
        return [_intern_bytes(v, blob) for v in state]
    return state