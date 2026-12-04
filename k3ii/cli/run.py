"""run：映射镜像、从复位入口执行、把未知访问全部记账。

P0 的验收不是「跑起来了」，而是「跑出来的日记能说明固件先碰了谁」。
P3 之后多一件事：停下来时必须说清是「撞墙」还是「在等」。
"""

import argparse
import json
import sys

from ..engine.cpu import Cpu
from ..engine import diag


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="run")
    ap.add_argument("--image", required=True)
    ap.add_argument("--mode", default="strict", choices=("strict", "discovery", "relaxed"))
    ap.add_argument("--max-ins", type=int, default=10000)
    ap.add_argument("--entry", default=None)
    ap.add_argument("--journal")
    ap.add_argument("--no-devices", action="store_true", help="不加载任何设备模型")
    ap.add_argument("--irq", type=lambda s: int(s, 0), default=0, help="注入的中断号")
    ap.add_argument("--irq-every", type=int, default=0, help="每 N 条指令注入一次 IRQ（0=不注入）")
    ap.add_argument("--irq-start", type=int, default=0, help="指令数超过此值后才开始注入")
    ap.add_argument("--timer", action="store_true", help="启用 0xF8100600 周期定时器（默认关闭）")
    # 2026-12-04：默认值从 27 改为 29，与 engine/cpu.py 的 Cpu.timer_irq 对齐。
    # 27 是历史值（早期照配置块 0x02153550 的常量建模），实测只有 IRQ29 有专用中断栈，
    # 见 docs/PENTAX-K3II-内核时间基冻结-2026-11-28.md §11。
    ap.add_argument("--timer-irq", type=lambda s: int(s, 0), default=29, help="定时器中断号（默认 29）")
    ap.add_argument("--timer-start", type=int, default=0, help="指令数超过此值后定时器才开始计数")
    ap.add_argument("--board", default="k3ii")
    ap.add_argument("--diagnose", action="store_true", help="打印停住原因诊断")
    args = ap.parse_args(argv)

    image = open(args.image, "rb").read()
    cpu = Cpu(image, mode=args.mode, with_devices=not args.no_devices,
              board_name=args.board)
    cpu.irq_period = args.irq_every
    cpu.irq_number = args.irq
    cpu.irq_start = args.irq_start
    cpu.timer_enable = args.timer
    cpu.timer_irq = args.timer_irq
    cpu.timer_start = args.timer_start
    entry = int(args.entry, 16) if args.entry else None
    stats = cpu.run(entry=entry, max_ins=args.max_ins)

    if args.journal:
        cpu.journal.write_jsonl(args.journal)

    print(json.dumps(stats, indent=2, ensure_ascii=True))
    if args.diagnose:
        print(json.dumps(diag.report(cpu, stats), indent=2, ensure_ascii=True))
    ok = stats["error"] is None or stats["stop_reason"] in ("strict-unknown-access",
                                                            "max-instructions")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
