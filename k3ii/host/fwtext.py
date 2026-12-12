# -*- coding: utf-8 -*-
"""固件文本渲染（B2 档）：直调**固件自己的** draw_string，得到固件画出的像素。

【它是什么 / 不是什么】
  是：在真实任务上下文里 bl 固件的文本渲染函数 0x0282AC54，让它把字符串按固件自己的
      字库（0x029E1170 偏移表 + 0x029E1314 命令流）与调色板（0x029E399C）画进一块缓冲。
      固件字节一个都不改（零补丁），我们只提供「画什么、画在哪」。
  不是：不是固件在自然运行里自发画的。真机上这里是 UI 服务层按事件调用的；
      本项目的稳态运行里没有任何界面任务被调度（_analysis/m14_b0_watch.py：60,000,000 条
      稳态窗口内 14 个界面站点全部 0 命中）。所以本模块属于 **B2：固件字库渲染 · 宿主触发（非自然调度）**，
      用它的界面必须标注这一句，不能冒充「自然调度」。

【实测依据（2026-12-09，脚本 _analysis/m14_b2_*.py）】
  * 0x0282AC54 = draw_string(fb, char* s, x, y, fb, stride_px, _, 前景色索引, 背景色索引)
      - x 以**字符列**计（×24 像素），y 以**行**计（×48 像素）
      - ⚠ 2026-12-13 实测（_analysis/m22_r02_place.py、m22_r02_bearing.py）：x **不是 0 基**——
        起点像素 = 24*(x+1)。证据：col=0 时**所有**字形（含 "_"、"|"、"."、"@"）的墨迹恒在
        x=24..47，说明整段文本右移一格，不是字形自带留白；col=1/2/4/8 时起点 48/72/120/216。
        负列与 0 等价（-1/-2/-3 实测都从 24 起）；16 个字符（=384 px）时墨迹占 0..383（被左移贴边）。
        ⇒ **一行最多放 stride/24 - 1 = 15 个字符格**，超过会位移/丢字（机制未定，标【未知】）。
      - 与之配套的负结论（_analysis/m22_layout_report.md）：draw_string 的 4 个调用点全是薄封装
        （0x025C9744/0x0269F430/0x0283EDF4/0x02862880），**固件里没有居中/换行/列宽排版函数**；
        排版只在 draw_string 内做「col*24 / line*48 / 每字 +24」。
      - 字符步进 24 像素、字形格 24×48、支持 0x20..0x86
      - 第 5 个参数与 r0 同值（实测：glyph_blit 的落点由栈上第 5 个参数决定）
  * 0x0282A940 = glyph_blit：把 2bpp 命令流展开成 32bpp 像素（每字节 4 像素，每行 6 字节）
  * 颜色是**调色板索引**，不是 RGB：表 0x029E399C 前 13 项是界面配色
      0=0xFE000000 黑 / 1=0xFEFF794C 橙 / 2=0xFE00CC00 绿 / 3=0xFEFFFF33 黄
      6=0xFE00FFFF 青 / 7=0xFEFFFFFF 白 / 10=0xFECCCCCC 浅灰 / 11=0xFE3F3F3F 深灰
  * 0x0282A938 是 `ldr r0,[pc,#0x3d8]; bx lr`，返回常数 0x4040A8C4 —— 这是固件自己的
    「帧缓冲变量」地址（那段内存是别的东西，不是干净的像素数组），所以本模块**自己给**
    一块干净缓冲，绝不往 0x4040A8C4 里画。

【与 k3ii/host/display.py 的关系】
  同一条链的两端：本模块产出像素（固件画的），display 的探针把像素交给固件上传函数。
  两者都不改固件字节。
"""

import struct
import zlib

DRAW_STRING = 0x0282AC54
GLYPH_BLIT = 0x0282A940
PALETTE = 0x029E399C
FB_GLOBAL = 0x4040A8C4

# 实测配色（调色板索引）
BLACK = 0
ORANGE = 1
GREEN = 2
YELLOW = 3
CYAN = 6
WHITE = 7
LIGHT_GREY = 10
DARK_GREY = 11

CELL_W = 24          # 字符步进（像素）
CELL_H = 48          # 字形行高（像素）
COL_ORIGIN_PX = 24   # 列参数 0 对应 x=24（实测：draw_string 的列是 1 基，见上）


def col_for_px(x_px, origin=COL_ORIGIN_PX):
    "想画到像素 x_px 时该传的列参数（= x/W - 1）。小于 0 视作 0（固件会截到 0）。"
    return max(0, int(x_px) // CELL_W - origin // CELL_W)
CH_MIN, CH_MAX = 0x20, 0x86      # draw_string 内部的范围检查

DEFAULT_STRIDE = 320
SCRATCH_BASE = 0x50000000        # 本模块自己的临时区（DRAM 惰性映射，不与 display 的 0x0F000000 冲突）


def _png(path, width, height, rows_rgb):
    raw = b"".join(b"\x00" + bytes(r) for r in rows_rgb)

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    open(path, "wb").write(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 6))
        + chunk(b"IEND", b""))


def renderable(text):
    "draw_string 会跳过的字符（不在 0x20..0x86 的）单独挑出来，便于调用方决定要不要替换。"
    return [c for c in text if not (CH_MIN <= ord(c) <= CH_MAX)]


class FirmwareText:
    """用固件自己的渲染器画字；画到本类管理的干净缓冲里。"""

    def __init__(self, cpu, base=SCRATCH_BASE, stride=DEFAULT_STRIDE, size=0x40000):
        self.cpu = cpu
        self.base = int(base)
        self.stride = int(stride)
        self.size = int(size)
        self.buf_off = 0x0000          # 像素缓冲
        self.text_off = size - 0x1000  # 字符串
        self.stk_off = size - 0x800    # 栈（向下生长，留 0x800）
        self.stub_off = size - 0x10    # 返回桩 b .
        self.uc = cpu.mu
        self.calls = 0

    # ---- 内部 ------------------------------------------------------
    def _call(self, fn, r0=0, r1=0, r2=0, r3=0, sp=None, limit=3_000_000):
        "在当前上下文里直调固件函数；返回 r0（没回到桩就是 None）。"
        from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                                       UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR,
                                       UC_ARM_REG_CPSR)
        from unicorn import UcError
        uc = self.uc
        stub = self.base + self.stub_off
        uc.mem_write(stub, b"\xFE\xFF\xFF\xEA")
        saved = [uc.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1,
                                          UC_ARM_REG_R2, UC_ARM_REG_R3,
                                          UC_ARM_REG_SP, UC_ARM_REG_LR)]
        hit = {"ok": False}

        def on_code(uc_, address, size, user):
            if address == stub:
                hit["ok"] = True
                uc_.emu_stop()

        import unicorn
        # 这里同时用了两件事，**别把因果关系搞反**（2026-12-13 四组合实测，
        # docs/PENTAX-K3II-直调协议-2026-12-13.md §3）：
        #   1) 直调前必须 uc.ctl_flush_tb() —— 这才是修法。
        #      不 flush 时，不论区间钩子还是全指令钩子，函数都回不到返桩：
        #      每次调用跑满 3,000,000 条（1.478 / 1.512 s）。
        #      有 flush 时两者都正常（10,219 条 / 0.026 / 0.030 s）。
        #   2) 全指令钩子只是"顺便更保险"（区间钩子在 TB 未刷新时可能不触发），不是修复本身。
        # 历史：2026-12-09 曾把原因写成"区间钩子失效"，那只解释了现象的一半。
        hook = uc.hook_add(unicorn.UC_HOOK_CODE, on_code)
        # 直调期间必须隔离中断：实测（_analysis/m16_auto_cost.py）机器跑过一段之后，
        # 定时器 IRQ 会插进这次「脱离上下文的调用」，导致函数回不到返桩、每次渲染从 1.5 s 变成 19 s。
        # 只在这一瞬间关掉定时器并把 CPSR 摆成「SVC 模式 + 屏蔽 IRQ」，退出时全部还原。
        cpsr0 = uc.reg_read(UC_ARM_REG_CPSR)
        timer0 = self.cpu.timer_enable
        self.cpu.timer_enable = False
        self.cpu._pending_irq = None
        self.cpu._irq_due = False
        self.cpu._due_irq = None
        self.cpu._wfi_resume = None
        uc.reg_write(UC_ARM_REG_CPSR, (cpsr0 & ~0x1F) | 0x13 | 0xC0)
        # 关键：清一次翻译块缓存。实测（_analysis/m16_slowwhy*.py）「先画一次 → 机器再 run() 过 →
        # 再画」时，返桩处的代码块已在 TB 缓存里，钩子不再触发，函数便跑满预算（3,000,000 条，慢 8 倍）。
        # 清 TB 后钩子在返桩处必然生效（87,389 条 / 0.2 s）。
        try:
            uc.ctl_flush_tb()
        except Exception:
            pass
        uc.reg_write(UC_ARM_REG_LR, stub)
        uc.reg_write(UC_ARM_REG_R0, r0)
        uc.reg_write(UC_ARM_REG_R1, r1)
        uc.reg_write(UC_ARM_REG_R2, r2)
        uc.reg_write(UC_ARM_REG_R3, r3)
        if sp is not None:
            uc.reg_write(UC_ARM_REG_SP, sp)
        try:
            self.cpu.run(entry=fn, max_ins=self.cpu.ins + int(limit))
        except UcError:
            pass
        finally:
            ret = uc.reg_read(UC_ARM_REG_R0) if hit["ok"] else None
            for reg, val in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                                 UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR), saved):
                uc.reg_write(reg, val)
            uc.reg_write(UC_ARM_REG_CPSR, cpsr0)
            self.cpu.timer_enable = timer0
            uc.hook_del(hook)
            self.cpu._stop_reason = ""
        self.calls += 1
        return ret

    # ---- 对外 ------------------------------------------------------
    def draw(self, text, col=0, line=0, lines=1, stride=None,
             color=WHITE, bg=BLACK, clear=True):
        """画一行文本，返回像素缓冲字节（stride*CELL_H*lines*4）。

        col / line 是**字符列 / 文本行**（固件约定：×24 / ×48 像素）。
        clear=True 时先把整块清零（相当于黑底）。
        """
        stride = self.stride if stride is None else int(stride)
        nbytes = stride * CELL_H * lines * 4
        if nbytes > self.text_off:
            raise ValueError("缓冲放不下：需要 %d 字节，临时区只有 %d" % (nbytes, self.text_off))
        dest = self.base + self.buf_off
        if clear:
            self.uc.mem_write(dest, b"\x00" * nbytes)
        saddr = self.base + self.text_off
        self.uc.mem_write(saddr, text.encode("latin-1", "replace") + b"\x00")
        sp = self.base + self.stk_off
        self.uc.mem_write(sp, struct.pack("<5I", dest, stride, 0, color & 0xFF, bg & 0xFF))
        self._call(DRAW_STRING, r0=dest, r1=saddr, r2=int(col), r3=int(line), sp=sp)
        return bytes(self.uc.mem_read(dest, nbytes))

    @staticmethod
    def to_rgb(buf, stride=DEFAULT_STRIDE, lines=1, bgra=False):
        "像素缓冲（32bpp）→ RGB 行列表，供 PNG 编码。"
        out = []
        for y in range(CELL_H * lines):
            row = bytearray()
            for x in range(stride):
                o = (y * stride + x) * 4
                v = int.from_bytes(buf[o:o + 4], "little")
                if bgra:
                    row += bytes((v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF))
                else:
                    row += bytes(((v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF))
            out.append(row)
        return out

    def save_png(self, path, buf, stride=None, lines=1, bgra=False):
        stride = self.stride if stride is None else int(stride)
        _png(str(path), stride, CELL_H * lines, self.to_rgb(buf, stride, lines, bgra))
        return str(path)

    @staticmethod
    def stats(buf):
        "统计非零像素与出现过的像素值（用来判断「固件到底画没画」）。"
        counts = {}
        nz = 0
        for i in range(0, len(buf), 4):
            word = buf[i:i + 4]
            if word != b"\x00\x00\x00\x00":
                nz += 1
                v = int.from_bytes(word, "little")
                counts[v] = counts.get(v, 0) + 1
        return {"pixels": len(buf) // 4, "nonzero": nz,
                "colors": dict(sorted(counts.items(), key=lambda kv: -kv[1]))}
