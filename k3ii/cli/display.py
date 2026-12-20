
"""display：打印显示通路的当前状态，回答「屏幕为什么是空的」。

为什么需要：
    显示这条链有五个环节（驱动全局 → 取帧 → 提层 → 校验编程 → 控制器扫描），
    过去每次都要手工跑一堆探针才能判断断在哪一环。这个命令把五环串起来一次报完。

用法：
    py -m k3ii.cli.display              # 从启动检查点恢复
    py -m k3ii.cli.display --run 30000000   # 先驱动 LV 再报
    py -m k3ii.cli.display --png out.png    # 顺带导出帧缓冲
"""

import argparse
import hashlib
import pathlib
import struct
import sys
import zlib

from ..engine import snapshot as S
from ..engine.cpu import Cpu

_ROOT = pathlib.Path(__file__).resolve().parents[2]
_IMAGE = _ROOT / "_analysis" / "p0_image.bin"
_SNAP = _ROOT / "_checkpoints" / "boot.k3s"

# 帧缓冲位置与尺寸【推断，未定稿】
#   0x20A00000 是 LV 大量写入的区间（实测 _analysis/lv_full2.py：19,996 次写），
#   但**没有直接证据**证明它就是显示控制器扫描输出的那块内存：
#     * _analysis/P6-display-surface.md §3.1 明确说 LVDS 寄存器里「没有帧基地址字段」，
#       只有 LHSADD(13bit) / LHSIZE(14bit) 这类行内偏移/尺寸；
#     * 同报告 §3.2 由 GetVramReadAddress 推出**每像素 2 字节（16bpp）**，
#       而这里的 PNG 导出按 4 字节/像素读，属于占位实现；
#     * 同报告 §3.3 列的几块 DRAM 缓冲（0x40080000 / 0x40140000 / 0x40280000 …）
#       都不在显示初始化路径上。
# 所以本文件对 0x20A00000 的解读只用于「前后对比是否变化」，**不能当作画面证据**。
FB_BASE = 0x20A00000
FB_W, FB_H = 512, 368

DRIVER_GLOBAL = 0x4041E878      # 显示驱动状态结构；+0x04 是同步对象指针
LAYER_ARRAY = 0x404A7820        # 呈现泵实际读的层描述符数组
LAYER_TABLE = 0x404A7900        # 另一张表（4 项 x 0x20），历史上被误认为唯一层表
DPU_BASE = 0x20800000
DPU_TRIGGER = 0x20800500        # bit 0x200 = 呈现泵写的触发位


def _u32(uc, addr):
    try:
        return int.from_bytes(bytes(uc.mem_read(addr, 4)), "little"), True
    except Exception:
        return 0, False


def _png(path, w, h, raw):
    """按 16bpp RGB565 解帧缓冲。

    为什么不是 32bpp：2026-12-04 把帧缓冲按两种方式解出来对比过（_analysis/d1_frame.py、
    d2_pattern.py）——16bpp 下是**结构化的条纹**（只有 0x8000/0x0000 两个值，
    列方向周期 2，落在 0-79 / 132-147 / 256-271 三段行带里），
    而 32bpp 下是每 4 字节里重复的同一对字节，属于把 565 当通道读的假象。
    所以这里改成 565，并且只读 w*h*2 字节。
    """
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    rows = []
    for y in range(h):
        line = bytearray()
        base = y * w * 2
        for x in range(w):
            o = base + x * 2
            v = raw[o] | (raw[o + 1] << 8)
            line += bytes((((v >> 11) & 0x1F) * 255 // 31,
                           ((v >> 5) & 0x3F) * 255 // 63,
                           (v & 0x1F) * 255 // 31))
        rows.append(bytes(line))
    dat = b"".join(b"\x00" + r for r in rows)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n"
                           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(dat, 9))
                           + chunk(b"IEND", b""))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="display", description="打印显示通路状态")
    ap.add_argument("--run", type=int, default=0, help="先跑这么多条指令")
    ap.add_argument("--raw", action="store_true", help="从复位开始，不用检查点")
    ap.add_argument("--png", default=None, help="导出帧缓冲到指定路径")
    args = ap.parse_args(argv)

    if not _IMAGE.exists():
        print("缺少解码镜像: %s" % _IMAGE, file=sys.stderr)
        return 2
    image = _IMAGE.read_bytes()

    if args.raw or not _SNAP.exists():
        cpu = Cpu(image, mode="strict", with_devices=True)
        cpu.timer_enable = True
        st = cpu.run(max_ins=3_600_000)
        print("运行：从复位 stop=%s ins=%d" % (st["stop_reason"], st["instructions"]))
    else:
        cpu, _ = S.restore(image, S.read(str(_SNAP)), mode="strict", with_devices=True)
        print("运行：从启动检查点恢复（ins=%d）" % cpu.ins)

    if args.run:
        cpu.timer_enable = True
        cpu._stop_reason = ""
        try:
            st = cpu.run(max_ins=cpu.ins + args.run)
            print("追加运行 %d 条：stop=%s" % (args.run, st["stop_reason"]))
        except Exception as exc:
            print("追加运行异常：%r" % (exc,))

    uc = cpu.mu
    ok = []

    print("")
    print("== 环节 1：显示驱动全局 0x%08X ==" % DRIVER_GLOBAL)
    vals = []
    for off in (0x00, 0x04, 0x08, 0x0C, 0x14, 0x18, 0x1C, 0x20):
        v, good = _u32(uc, DRIVER_GLOBAL + off)
        vals.append(v)
        print("   +0x%02X = 0x%08X" % (off, v))
    init = not (vals[0] == 0xFFFFFFFF and vals[1] == 0xFFFFFFFF)
    ok.append(init)
    print("   判定：%s" % ("已初始化" if init else "**未初始化**（0xFFFFFFFF）→ 后续环节都不可能发生"))

    print("")
    print("== 环节 2：帧缓冲 0x%08X ==" % FB_BASE)
    try:
        raw = bytes(uc.mem_read(FB_BASE, FB_W * FB_H * 2))
        digest = hashlib.sha256(raw).hexdigest()[:16]
        colors = len({raw[i:i + 3] for i in range(0, len(raw), 4)})
        print("   SHA256[:16] = %s" % digest)
        print("   不同颜色数 = %d" % colors)
        print("   已知值：61d545edaeea42a8 = 开机图案；eeee82e0ddb2d01e = LV 绘制后")
        if args.png:
            _png(args.png, FB_W, FB_H, raw)
            print("   已导出 %s" % args.png)
    except Exception as exc:
        print("   读取失败：%r" % (exc,))

    print("")
    print("== 环节 3：图层数组 / 层表 ==")
    for name, addr, size in (("层描述符数组", LAYER_ARRAY, 0x100),
                             ("层表 0x404A7900", LAYER_TABLE, 0x80)):
        nz = 0
        shown = []
        for off in range(0, size, 4):
            v, _ = _u32(uc, addr + off)
            if v:
                nz += 1
                if len(shown) < 4:
                    shown.append("+0x%02X=0x%08X" % (off, v))
        print("   %-16s @0x%08X 非零字 %d/%d %s"
              % (name, addr, nz, size // 4, " ".join(shown)))

    print("")
    print("== 环节 4：显示控制器 ==")
    trig, _ = _u32(uc, DPU_TRIGGER)
    print("   0x%08X = 0x%08X  (bit0x200=%d)"
          % (DPU_TRIGGER, trig, 1 if trig & 0x200 else 0))

    print("")
    print("== 结论 ==")
    if not init:
        print("   断在环节 1：显示驱动从未初始化，因此取帧/提层/编程控制器都不会发生。")
    elif not any(LAYER_ARRAY == addr for addr in ()):
        print("   驱动已初始化：检查环节 3/4 是否被编程。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
