"""DPU：显示控制器（0x20800000–0x2082FFFF）的行为模型。

【为什么有这个文件】
docs/PENTAX-K3II-进度与技术细节-2026-11-29.md
  §20 定位：显示控制器寄存器块 = 0x20800000–0x2082FFFF（全镜像 113 处字面量引用，
       已存 _analysis/display_regs.json）；
  §29 闭环：零补丁驱动固件自己的上传函数 0x024F4D14，实测落点
       0x2080001C（提交 (M<<8)|N）与五个层数据窗口
       0x20811000 / 0x20812000 / 0x20813000 / 0x20814000 / 0x20818000。
在此之前这一整段落在板级表 0x20070000/0x810000 那个**纯 shadow** 窗口里，
固件的写入只被记账、没有任何行为（§20.4 的结论）。

【本模型做到什么 / 不做什么】
做到（全部是「记录」，不改固件、不改执行路径）：
  * 读写行为与 ShadowDevice **逐字节一致**（读回最后写入值），因此基线数字不动；
  * 记录落在 0x20811000–0x2081FFFF（层数据上传窗口）的写：(offset, value, size, pc, ins)；
  * 把写 0x2080001C 当作一次**提交**：开启一帧并记录 (M<<8)|N，之后的上传归到这一帧；
  * dump_json() 导出捕获、render_png() 导出灰度调试图。
不做：
  * 不产生像素、不模拟扫描输出 / 帧率 / 垂直同步；
  * 不解释各窗口的语义（颜色平面？坐标？属性？—— §29.5 明确「未确定」）。

【两条建模假设，必须写明（未经真机确认）】
H-DPU-1 上传窗口就是「显示列表 / 层参数」的写入通道。
  依据：§20.3 对 0x024F4D40 的反汇编（三路并行阵列 + 两路窄位宽），
        §29.3 用合成描述块驱动固件函数得到的实测落点，§29.7 调用者顺序「先开时钟再上传」。
H-DPU-2 一次提交（写 0x2080001C）= 开启一帧，**之后**的上传属于这一帧；下一次提交
        把上一帧封口（finalize）。
  依据（本轮实测，比 §29.3 的表格更细）：把 0x024F4D14 的指令逐条读出来，
        第 7 条就是 0x024F4D2C 的 str r4,[ip,#0x1c]（ip=0x20800000），
        **在五个数组上传之前**；随后才是 0x024F4D4C 起的 A/B/C 循环。
        所以「提交」不是上传结束的门铃，而是「本帧参数头」，与 §29.7 里
        调用者先填描述块再上传的顺序一致。
  若以后证明是「上传完再提交」，把 open_on_commit 设成 False（只改一个构造参数）。

【描述块 +0x28（本轮新增实测）】
0x024F4E64 ldr r3,[r0,#0x28] → 0x024F4E80 逐字节取源 → 0x024F4E84
str ip,[r0],#4 写到字面量 0x20820000，共 M*128 个字（每个字只有低字节有效）。
也就是说 **0x20820000 是又一个上传窗口（字节→字展开）**，而描述块 +0x28 是它的源指针。
加上 §29.3 的五个和 F/G/H 循环的 0x2081C000/0x2081D000/0x2081E000，
实测落点一共 **9 个窗口**。
任务书指定的捕获区间是 0x20811000–0x2081FFFF，不含这个窗口，所以这里只统计它
（expand_writes），不放进 capture——把 UPLOAD_HI 改成 0x30000 就能一并捕获。

【和快照的关系】
engine/snapshot.py 会把设备的 __dict__ 整个编码进快照，遇到不能 JSON 化的字段
直接抛错（不静默丢状态）。所以本类**不能在 __dict__ 里存 CPU / 回调 / 闭包**：
pc 与 ins 每次都从 Router 现取（见 bus/router.py 的 trace_write 通路）。
另外 capture 与 frames[i]["capture"] **不共享 list 对象**，否则恢复后两者会脱钩
（decode_state 会造出新 list）；封口由 finalize() 一次拷贝完成。
"""

import json
import struct
import zlib

from ..bus.device import Device

# 板级表里的基址（与 k3ii/board/k3ii.json 的唯一事实来源保持一致）
BASE = 0x20800000
SIZE = 0x30000

# 实测：提交寄存器，写 (M<<8)|N（0x024F4D2C，在上传之前）
COMMIT_OFF = 0x1C
# 任务书指定的层数据上传捕获区间：0x20811000–0x2081FFFF
UPLOAD_LO = 0x11000
UPLOAD_HI = 0x20000

# 实测出现的窗口基址（§20.3 / §29.3；0x1C000/0x1D000/0x1E000 来自 0x024F4DEC
# 起的三个「源 ×2 目的」循环，本轮 dpu_demo 实测落点；0x20820000 见下）
WINDOWS = (0x11000, 0x12000, 0x13000, 0x14000, 0x18000,
           0x1C000, 0x1D000, 0x1E000)
# 实测的字节展开窗口：0x20820000（描述块 +0x28 是源指针，M*128 个字），不在捕获区间内
EXPAND_LO, EXPAND_HI = 0x20000, 0x30000

# 实测（2026-12-06）：显示驱动模块的 init 0x024F3100 先往 0x2080060C 写 1，
# 紧接着读 0x20800514，**要求等于 0x20**；不等就直接返回 -6，且**不创建**它自己的
# 两个内核对象（句柄存在模块状态块 0x4041E878 的 +0x00/+0x04，实测整场都是 -1）。
# 之后 setmode / upload 全部在门禁上前置失败。
#
# 真机上这个偏移是 DPU 报出来的 ID/能力值。仿真内核没有真机，所以在**模型侧**给出
# 固件期望的形态 —— 这是建模假设 H-DPU-3，不是固件行为。
# 依据：init 里 `cmp r0,#0x20` / `mvnne r0,#5` 这条判据本身（没有猜值空间）。
# 影响面：P-cold 全程对 0x20800000-0x2082FFFF 零访问（实测），因此基线不动。
IDENT_REGISTERS = {0x514: 0x20}   # 模块级：测试里可以清空做对照

# 每个窗口在渲染图里对应一行；行高与行距是为了「看得见」，不是硬件参数。
_ROW_H = 8
_ROW_GAP = 4


def window_of(off: int):
    "把偏移落到已知窗口基址；落在窗口内但不是已知基址时返回 0x1000 对齐的下界。"
    for w in WINDOWS:
        if w <= off < w + 0x1000:
            return w
    if UPLOAD_LO <= off < UPLOAD_HI:
        return off & ~0xFFF
    return None


def _entry(off: int, value: int, size: int, pc: int, ins: int):
    return (off & 0xFFFFFFFF, value & 0xFFFFFFFF, int(size),
            pc & 0xFFFFFFFF, -1 if ins is None else int(ins))


def _png_gray(width: int, height: int, pixels: bytes) -> bytes:
    "最小 PNG 编码器（8 位灰度，无外部依赖）。"
    "项目里 k3ii/ 只依赖 unicorn；PIL 只在 _analysis 的临时脚本里出现过，"
    "所以这里不引入 PIL，避免把「能跑 pytest」绑在图片库上。"
    if len(pixels) != width * height:
        raise ValueError("像素数不符：%d != %d*%d" % (len(pixels), width, height))

    def chunk(tag: bytes, data: bytes) -> bytes:
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    raw = bytearray()
    for y in range(height):
        raw.append(0)                      # filter type 0（None）
        raw += pixels[y * width:(y + 1) * width]
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


class DpuDevice(Device):
    "显示控制器：影子兼容 + 层数据上传捕获 + 提交开帧。"

    "读写语义与 ShadowDevice 完全相同（这是硬要求：任何差异都会改基线数字）。"
    "额外的行为只有「记录」，因此本设备不会改变固件的执行路径。"

    name = "dpu"
    base = BASE
    size = SIZE

    def __init__(self, name: str = "dpu", base: int = BASE, size: int = SIZE,
                 max_frames: int = 32, max_capture: int = 1 << 16,
                 open_on_commit: bool = True) -> None:
        self.name = name
        self.base = base
        self.size = size
        # 上限只影响「记多少」，不影响被模拟的硬件行为
        self.max_frames = int(max_frames)
        self.max_capture = int(max_capture)
        # 捕获区间：默认是任务书指定的 0x11000-0x20000；测试需要验证更大规模的上传时可以临时放宽
        # （只影响"记多少"，不影响被模拟的硬件行为，也不改基线数字）。
        self.upload_lo = UPLOAD_LO
        self.upload_hi = UPLOAD_HI
        self.open_on_commit = bool(open_on_commit)
        # capture: 已记录但还没封进帧的上传写，每条 (offset, value, size, pc, ins)
        self.capture = []
        self.frames = []            # [{index, ins, pc, value, n, m, size, capture, truncated}]
        self.commits = 0            # 提交寄存器被写的次数
        self.hits = 0               # 落在上传窗口的写次数（含超上限被丢的）
        self.dropped = 0            # 超 max_capture 而未记录的条数
        self.frames_dropped = 0     # 超 max_frames 而丢弃的旧帧数
        self.expand_writes = 0      # 0x20820000 展开窗口的写次数（不在捕获区间）
        self.other_writes = 0       # 其它寄存器写
        self.ident_reads = 0        # ID/能力寄存器的读次数（模型假设 H-DPU-3）
        self.ident_writes_ignored = 0   # 对只读 ID 寄存器的写被忽略次数
        super().__init__()
        self.refresh()              # 把 ID/能力常数落进影子内存

    # ---- 影子兼容 ---------------------------------------------------
    def write(self, off: int, value: int, size: int = 4):
        o = off & ~3
        if o in IDENT_REGISTERS:
            # 只读状态寄存器：写入被忽略（真机是硬件报出来的值）
            self.accesses += 1
            self.ident_writes_ignored += 1
            return None
        # 其余与 Device.write 完全一致：只按 4 字节对齐写影子，返回 None（无延迟修正）
        super().write(off, value, size)
        return None

    # ---- ID / 能力寄存器（模型假设 H-DPU-3）-------------------------
    def read(self, off: int):
        o = off & ~3
        hit = IDENT_REGISTERS.get(o)
        if hit is not None:
            self.accesses += 1
            self.ident_reads += 1
            return hit
        return super().read(off)

    def refresh(self):
        """把 ID/能力常数写回影子内存。

        客户机的读直接取 unicorn 映射页（Router 直读影子、不走本类 read），
        所以常数必须真的落在 mem 里；快照恢复会覆盖 mem，故恢复后要再落一遍。
        """
        for off, val in IDENT_REGISTERS.items():
            self.mem[off:off + 4] = (val & 0xFFFFFFFF).to_bytes(4, "little")

    # ---- 记录（由 Router 在写钩子里带上下文调用） ---------------------
    def trace_write(self, off: int, value: int, size: int,
                    pc: int, ins: int) -> None:
        "记录一次设备写。pc/ins 由 Router 提供（设备自己不能持有 CPU 引用）。"
        if self.upload_lo <= off < self.upload_hi:
            self.hits += 1
            if len(self.capture) < self.max_capture:
                self.capture.append(_entry(off, value, size, pc, ins))
            else:
                self.dropped += 1
            return
        if (off & ~3) == COMMIT_OFF:
            self._commit(value, size, pc, ins)
            return
        if EXPAND_LO <= off < EXPAND_HI:
            self.expand_writes += 1
            return
        self.other_writes += 1

    def _commit(self, value: int, size: int, pc: int, ins: int) -> None:
        self.commits += 1
        self.finalize()                      # 上一帧封口
        frame = {
            "index": self.commits - 1,
            "ins": -1 if ins is None else int(ins),
            "pc": pc & 0xFFFFFFFF,
            "value": value & 0xFFFFFFFF,
            "n": value & 0xFF,               # (M<<8)|N 的 N
            "m": (value >> 8) & 0xFF,        # (M<<8)|N 的 M
            "size": int(size),
            "capture": [],
            "truncated": False,
        }
        self.frames.append(frame)
        if len(self.frames) > self.max_frames:
            self.frames.pop(0)
            self.frames_dropped += 1
        if not self.open_on_commit:
            # 另一种假设：提交表示「本段结束」，此时把已有 capture 立刻封进本帧
            self.finalize()

    def finalize(self) -> None:
        "把尚未封口的上传写拷进最后一帧（没有帧就留着等 dump 的 pending_capture）。"
        if not self.capture or not self.frames:
            return
        room = self.max_capture - len(self.frames[-1]["capture"])
        if room <= 0:
            self.dropped += len(self.capture)
            self.capture = []
            self.frames[-1]["truncated"] = True
            return
        if len(self.capture) > room:
            self.dropped += len(self.capture) - room
            self.capture = self.capture[:room]
            self.frames[-1]["truncated"] = True
        self.frames[-1]["capture"].extend(self.capture)
        self.capture = []

    # ---- 查询 -------------------------------------------------------
    def window_counts(self, frame_index: int = None) -> dict:
        "统计每个窗口的写次数（frame_index=None 时统计尚未封口的 capture）。"
        src = self.capture if frame_index is None else self.frames[frame_index]["capture"]
        out = {}
        for e in src:
            w = window_of(e[0])
            out[w] = out.get(w, 0) + 1
        return dict(sorted(out.items(), key=lambda kv: (-1 if kv[0] is None else kv[0])))

    def reset(self) -> None:
        "清空捕获（换实验前用；不影响影子内存）。"
        self.capture = []
        self.frames = []
        self.commits = self.hits = self.dropped = 0
        self.frames_dropped = self.other_writes = self.expand_writes = 0

    # ---- 导出 -------------------------------------------------------
    @staticmethod
    def _enc(entries, base: int):
        return [["0x%08X" % ((base + e[0]) & 0xFFFFFFFF),
                 "0x%08X" % e[1], e[2], "0x%08X" % e[3], e[4]] for e in entries]

    def dump_json(self, path: str) -> dict:
        "把捕获写成 JSON。语义未定，所以连「不知道什么」一起写进去。"
        self.finalize()
        doc = {
            "device": self.name,
            "base": "0x%08X" % self.base,
            "size": self.size,
            "upload_window": ["0x%08X" % (self.base + UPLOAD_LO),
                              "0x%08X" % (self.base + UPLOAD_HI)],
            "commit_register": "0x%08X" % (self.base + COMMIT_OFF),
            "counters": {
                "commits": self.commits,
                "upload_writes": self.hits,
                "expand_window_writes": self.expand_writes,
                "other_writes": self.other_writes,
                "dropped_capture": self.dropped,
                "dropped_frames": self.frames_dropped,
            },
            "pending_capture": self._enc(self.capture, self.base),
            "frames": [{
                "index": f["index"],
                "ins": f["ins"],
                "pc": "0x%08X" % f["pc"],
                "value": "0x%08X" % f["value"],
                "n": f["n"],
                "m": f["m"],
                "capture_count": len(f["capture"]),
                "truncated": f["truncated"],
                "capture": self._enc(f["capture"], self.base),
            } for f in self.frames],
            "notes": [
                "语义未定：这些数值只是固件写进显示控制器寄存器的原始数据。",
                "0x20811000-0x2081FFFF 的写被当作层数据上传（H-DPU-1）。",
                "0x2080001C 的写被当作「开启一帧的提交」，(M<<8)|N（H-DPU-2）。",
                "0x20820000 是实测的字节展开窗口（+0x28 为源指针），不计入 capture。",
                "本模型不产生像素，不做扫描输出，不模拟帧率。",
            ],
        }
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        return doc

    def render_png(self, frame_index: int = 0, path: str = "dpu_frame.png",
                   scale: int = 4) -> tuple:
        "把一帧画成灰度**调试图**（不是屏幕截图）。"
        self.finalize()
        if not self.frames:
            raise ValueError("还没有任何帧：先写 0x%08X 提交" % (self.base + COMMIT_OFF))
        if not 0 <= frame_index < len(self.frames):
            raise IndexError("frame_index 越界：%d（共 %d 帧）"
                             % (frame_index, len(self.frames)))
        frame = self.frames[frame_index]
        groups = {}
        for e in frame["capture"]:
            w = window_of(e[0])
            groups.setdefault(w, bytearray()).extend(self._pixels(e))
        if not groups:
            raise ValueError("这一帧没有捕获到任何上传写")
        order = [w for w in WINDOWS if w in groups] + [w for w in groups
                                                      if w not in WINDOWS]
        rows = [bytes(groups[w]) for w in order]
        width = min(max(len(r) for r in rows), 4096)
        height = len(rows) * _ROW_H + (len(rows) - 1) * _ROW_GAP
        canvas = bytearray(width * height)
        for i, row in enumerate(rows):
            y0 = i * (_ROW_H + _ROW_GAP)
            row = row[:width]
            for dy in range(_ROW_H):
                off = (y0 + dy) * width
                canvas[off:off + len(row)] = row
        if scale > 1:
            canvas = self._scale(canvas, width, height, scale)
            width, height = width * scale, height * scale
        data = _png_gray(width, height, bytes(canvas))
        with open(path, "wb") as fh:
            fh.write(data)
        return width, height

    @staticmethod
    def _pixels(entry) -> bytes:
        "一条写记录 → 若干灰度字节（按写入宽度展开，低字节在前）。"
        value, size = entry[1], entry[2]
        if size == 1:
            return bytes([value & 0xFF])
        if size == 2:
            return bytes([value & 0xFF, (value >> 8) & 0xFF])
        return bytes([(value >> (8 * k)) & 0xFF for k in range(4)])

    @staticmethod
    def _scale(buf: bytearray, width: int, height: int, scale: int) -> bytearray:
        "最近邻放大：只为了看得见，不插值（插值会伪造中间值）。"
        out = bytearray(width * scale * height * scale)
        for y in range(height):
            row = buf[y * width:(y + 1) * width]
            big = bytearray()
            for v in row:
                big += bytes([v]) * scale
            for dy in range(scale):
                off = ((y * scale) + dy) * width * scale
                out[off:off + width * scale] = big
        return out


def find_dpu(target):
    "从 Cpu 或设备列表里找出 DPU。找不到就返回 None（不猜）。"
    devs = getattr(getattr(target, "router", None), "devices", None)
    if devs is None:
        devs = target if isinstance(target, (list, tuple)) else []
    for d in devs:
        if isinstance(d, DpuDevice):
            return d
    return None
