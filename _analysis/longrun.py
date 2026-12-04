
"""长程运行助手：跑到指定计数指令，并定期打印进度。

为什么需要它（见 docs/PENTAX-K3II-启动阻塞点-2026-11-28.md §10）：
  * 固件里存在 16 位重试循环（最多 65,535 个 tick），换算成计数指令是十亿量级；
  * 20M 量级的旧口径看不出有没有卡死；
  * 但跑到 3e9 以上时墙钟不可控，需要能看到「跑到哪了、在干什么」。

用法：
    py -3 _analysis/longrun.py 2000000000            # 跑到 2e9
    py -3 _analysis/longrun.py 3000000000 --every 200000000

注意：本脚本只做观测，不改变任何模型；基线不受影响。
"""

import sys
import time

sys.path.insert(0, ".")
import unicorn
from k3ii.engine.cpu import Cpu


def main() -> int:
    target = int(sys.argv[1]) if len(sys.argv) > 1 else 1_000_000_000
    every = 200_000_000
    if "--every" in sys.argv:
        every = int(sys.argv[sys.argv.index("--every") + 1])

    img = open("_analysis/p0_image.bin", "rb").read()
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.timer_enable = True

    marks = []
    def on_code(uc, addr, size, user):
        # 只在跨过 every 的整数倍时记一笔，避免每条指令都打印
        if cpu.ins // every > len(marks):
            marks.append((cpu.ins, cpu.timer_ticks, cpu.wfi_count, addr))
    cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)

    t0 = time.time()
    stats = cpu.run(max_ins=target)
    el = time.time() - t0

    for ins, ticks, wfi, addr in marks:
        print("  ins=%-12d ticks=%-7d wfi=%-7d pc=0x%08X" % (ins, ticks, wfi, addr))

    def rd(a):
        try:
            return int.from_bytes(cpu.mu.mem_read(a, 4), "little")
        except Exception:
            return None

    uart = ""
    for d in cpu.router.devices:
        if hasattr(d, "get_text"):
            uart = d.get_text()

    print()
    print("elapsed   %.1fs" % el)
    print("ins       %d" % stats["instructions"])
    print("stop      %s" % stats["stop_reason"])
    print("ticks     %d  taken=%d  wfi=%d" % (stats["timer_ticks"], stats["irq"]["taken"],
                                              stats["wfi"]))
    print("console   %d chars" % len(uart))
    print("journal   %d" % stats["journal"])
    print("INIT      state=0x%02X" % int.from_bytes(cpu.mu.mem_read(0x409F8008 + 0x3B, 1), "little"))
    print("per-cpu   cur=0x%08X ready=0x%08X" % (rd(0x409F6820) or 0, rd(0x409F6824) or 0))
    last = cpu.journal.records[-1] if cpu.journal.records else None
    if last is not None:
        print("last      ins=%d pc=0x%08X %s addr=0x%08X %s %s" % (
            last.ins, last.pc, last.kind, last.addr, last.region, last.reason))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
