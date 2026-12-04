
"""hoststate：打印固件当前的任务/同步状态，用于判断「系统卡在哪」。

为什么单独做一个命令：
    本项目的分析经常要回答「现在有多少任务在等、分别等什么」。
    过去每次都临时写脚本，答案散落在不同输出里。
    这个命令把它固定下来，输出格式稳定，可以贴进文档、也可以 diff。

用法：
    py -m k3ii.cli.hoststate                  # 从启动检查点恢复
    py -m k3ii.cli.hoststate --raw            # 从复位跑到严格基线
    py -m k3ii.cli.hoststate --top 5          # 只打印等待对象最多的前 5 组
"""

import argparse
import collections
import pathlib
import sys

from ..engine import snapshot as S
from ..engine.cpu import Cpu
from ..host.probe import (GuestCall, OBJECT_TABLE, OBJECT_STRIDE, STATE_DORMANT,
                          STATE_READY, STATE_RUNNING, STATE_WAITING)

_STATE_NAME = {STATE_RUNNING: "运行", STATE_WAITING: "等待",
               STATE_READY: "就绪", STATE_DORMANT: "休眠"}

_ROOT = pathlib.Path(__file__).resolve().parents[2]
_IMAGE = _ROOT / "_analysis" / "p0_image.bin"
_SNAP = _ROOT / "_checkpoints" / "boot.k3s"

_MAIN_REGION = [
    (0x024B0000, 0x02500000, "DPU/显示驱动"),
    (0x02500000, 0x02600000, "驱动层"),
    (0x02600000, 0x02680000, "LV/应用"),
    (0x02680000, 0x02700000, "应用2(工作线程)"),
    (0x02700000, 0x02800000, "库层"),
    (0x02800000, 0x02900000, "底层/图像"),
    (0x02090000, 0x020B0000, "交换机"),
    (0x02130000, 0x02160000, "内核"),
]


def _region(addr):
    if addr is None:
        return "?"
    for lo, hi, name in _MAIN_REGION:
        if lo <= addr < hi:
            return name
    return "其他"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="hoststate", description="打印固件任务与同步状态")
    ap.add_argument("--raw", action="store_true", help="从复位开始跑，不用检查点")
    ap.add_argument("--ins", type=int, default=3_600_000, help="--raw 时的指令上限")
    ap.add_argument("--top", type=int, default=8, help="打印前 N 组等待对象")
    args = ap.parse_args(argv)

    if not _IMAGE.exists():
        print("缺少解码镜像: %s" % _IMAGE, file=sys.stderr)
        return 2
    image = _IMAGE.read_bytes()

    if args.raw or not _SNAP.exists():
        if not args.raw:
            print("警告：检查点不存在，退回 --raw 模式", file=sys.stderr)
        cpu = Cpu(image, mode="strict", with_devices=True)
        cpu.timer_enable = True
        st = cpu.run(max_ins=args.ins)
        print("运行：stop=%s 指令=%d" % (st["stop_reason"], st["instructions"]))
    else:
        cpu, _ = S.restore(image, S.read(str(_SNAP)), mode="strict", with_devices=True)
        print("运行：从启动检查点恢复（ins=%d）" % cpu.ins)

    gc = GuestCall(cpu)
    print("内核对象表：0x%08X，步长 0x%X" % (OBJECT_TABLE, OBJECT_STRIDE))
    print("")

    rows = []
    for slot in range(96):
        stt = gc.task_state(slot)
        if stt is None:
            break
        rows.append((slot, stt, gc.task_main(slot), gc.task_wait_object(slot)))

    counts = collections.Counter(r[1] for r in rows)
    print("任务槽：%d 个" % len(rows))
    print("状态分布：" + "，".join("%s=%d" % (_STATE_NAME.get(k, k), v)
                                   for k, v in sorted(counts.items())))
    print("")

    by_region = collections.defaultdict(list)
    for slot, stt, mn, wo in rows:
        if stt == STATE_WAITING:
            by_region[_region(mn)].append((slot, mn, wo))
    print("等待中的任务按入口区分布：")
    for reg in sorted(by_region, key=lambda r: -len(by_region[r])):
        print("  %-18s %d 个" % (reg, len(by_region[reg])))
    print("")

    waiters = collections.Counter(wo for _, stt, _, wo in rows
                                  if stt == STATE_WAITING and wo)
    print("被等待最多的同步对象（前 %d）：" % args.top)
    for wo, n in waiters.most_common(args.top):
        inside = OBJECT_TABLE <= wo < OBJECT_TABLE + 210 * OBJECT_STRIDE
        tag = "句柄 0x%02X" % GuestCall.object_handle(wo) if inside else "表外(邮箱?)"
        slots = [s for s, stt, _, w in rows if stt == STATE_WAITING and w == wo]
        print("  0x%08X  %-14s 等待任务 %2d 个: %s"
              % (wo, tag, n, ", ".join(str(s) for s in slots[:10])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
