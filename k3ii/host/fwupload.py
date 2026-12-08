# -*- coding: utf-8 -*-
"""把一块像素缓冲交给**固件自己的层上传函数** 0x024F4D14（B2 链路的第二段）。

【它做什么】
  填一个 10 字描述块 + `+0x28`，然后 bl 固件函数：
      A 源（字）-> 0x20811000 起     B 源（半字）-> +0x1000
      C 源（字）-> +0x2000            D 源（半字）/ E 源（字节）-> 后续窗口
  固件自己算提交值 `(M<<8)|N` 写 0x2080001C，自己把数据搬进显示控制器窗口。
  我们只提供描述块与源缓冲；**固件字节一个都不改**。

【为什么需要】
  只有「固件画出来」还不够，还要「固件自己搬上去」才叫上屏链路。实测（2026-12-09）：
  把固件画的 4,608 个字传过去，DPU 捕获逐字相同 100%（_analysis/m14_r02b_chain.py）。

【描述块字段（实测，见 k3ii/devices/dpu.py 与 0x024F4D14 的反汇编）】
  0x00 N   0x04 A   0x08 B   0x0C C   0x10 D   0x14 E   0x18 M   0x1C F   0x20 G   0x24 H   0x28 X
  各窗口按 N*8 / N*4 / N*32 / M*8 / M*4 / M*128 取数。
"""

import struct

FRAME_FN = 0x024F4D14
COMMIT_OFF = 0x1C
WINDOW_A = 0x11000          # 相对 DPU 基址

SCRATCH_BASE = 0x5A000000
# 分区尺寸按「一页两行固件字库文本」量级预留：源贴在别处（调用方给地址），
# 这里只放 B/C/D/E/X 这些必须存在的旁路缓冲 + 描述块/栈/返桩。
LAYOUT = {                  # 相对 SCRATCH_BASE 的分区
    "A": 0x00000, "B": 0x40000, "C": 0x60000, "D": 0xA0000, "E": 0xC0000,
    "X": 0x100000, "DESC": 0x101000, "SP": 0x102000, "STUB": 0x102FF0,
}
REGION_SIZE = {             # 每个分区的可用字节数（_prepare 会检查）
    "B": 0x20000, "C": 0x40000, "D": 0x20000, "E": 0x40000, "X": 0x1000,
}
SCRATCH_SIZE = 0x104000


class FirmwareUpload:
    """把缓冲交给固件的层上传函数，并读回 DPU 捕获。"""

    def __init__(self, cpu, base=SCRATCH_BASE, m=2):
        self.cpu = cpu
        self.base = int(base)
        self.m = int(m)
        self.uc = cpu.mu
        self.calls = 0

    # ---- 内部 ------------------------------------------------------
    def _addr(self, key):
        return self.base + LAYOUT[key]

    def _prepare(self, source_addr, n):
        "填描述块；B/C/D/E/X 一律指向清零区（只关心窗口 A 的结果）。"
        need = {"B": n * 4 * 2, "C": n * 8 * 4, "D": n * 4 * 2, "E": n * 32, "X": 0x400}
        for key, nbytes in need.items():
            room = REGION_SIZE[key]
            if nbytes > room:
                raise ValueError("N 太大：%s 分区需要 %d 字节、只有 %d（N=%d）"
                                 % (key, nbytes, room, n))
            self.uc.mem_write(self._addr(key), b"\x00" * min(nbytes, room))
        words = [n, source_addr, self._addr("B"), self._addr("C"),
                 self._addr("D"), self._addr("E"), self.m,
                 self._addr("D"), self._addr("E"), self._addr("D")]
        self.uc.mem_write(self._addr("DESC"),
                          b"".join(struct.pack("<I", w & 0xFFFFFFFF) for w in words))
        self.uc.mem_write(self._addr("DESC") + 0x28,
                          struct.pack("<I", self._addr("X")))

    def _call(self):
        "用上电探针的直调机制（它会处理 LR 返桩、寄存器保存与中断屏蔽）。"
        from .display_bringup import DisplayBringup

        if getattr(self, "_bringup", None) is None:
            self._bringup = DisplayBringup(self.cpu)
        return self._bringup.call(FRAME_FN, self._addr("DESC"), limit=6_000_000)

    # ---- 对外 ------------------------------------------------------
    def push(self, source_addr, n_bytes=None, n=None, capture_limit=None):
        """上传 source_addr 处的缓冲。返回 {ret, n, words, entries}。

        words 是按固件写入顺序还原的 32 位字（窗口 A），可用于与原缓冲逐字核对。
        """
        from ..devices.dpu import find_dpu

        if n is None:
            if n_bytes is None:
                raise ValueError("需要 n_bytes 或 n")
            n = int(n_bytes) // 32
        n = int(n)
        self._prepare(source_addr, n)
        dpu = find_dpu(self.cpu)
        old_limit = None
        if dpu is not None:
            if capture_limit is not None:
                # DPU 模型默认只记 65,536 条上传写；整页上传会超，调用方可以临时抬高上限
                old_limit = dpu.max_capture
                dpu.max_capture = int(capture_limit)
            dpu.reset()
        ret = self._call()
        self.calls += 1
        if dpu is not None:
            dpu.finalize()
            if old_limit is not None:
                dpu.max_capture = old_limit
        entries = []
        if dpu is not None and dpu.frames:
            cap = dpu.frames[0]["capture"]
            entries = [cap[i] for i in range(0, min(len(cap), 3 * n * 8), 3)]
        words = [int(e[1]) & 0xFFFFFFFF for e in entries]
        return {"ret": ret, "n": n, "words": words, "entries": entries,
                "dpu": dpu, "commit": None if dpu is None else dpu.commits}
