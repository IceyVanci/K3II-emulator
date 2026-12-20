"""audit：按「设备 + 偏移」统计真实访问，用来核对模型和固件行为是否自洽。

用途（Step 6 的判据）：DDR 那 12 个状态寄存器现在是「恒返回 1」的假设
（H-DDR-READY）。这个工具回答的是：
    * 固件到底读了哪些偏移、读了多少次？
    * 每个偏移读到的值变过吗？（不变 = 要么是常量，要么是死等）
    * 有没有偏移被读了成百上千次却从来没人写？（那就是纯轮询点）
把它和 board json 里的 evidence 对一遍，能立刻看出哪些偏移是模型凭空补的。
"""

import argparse
import collections
import json
import sys

import unicorn
from unicorn.arm_const import UC_ARM_REG_PC

from ..engine.cpu import Cpu


def audit(image: bytes, max_ins: int = 1000000, board: str = "k3ii",
          mode: str = "strict") -> dict:
    cpu = Cpu(image, mode=mode, with_devices=True, board_name=board)
    devs = list(cpu.router.devices)

    reads = collections.Counter()          # (dev_name, off) -> n
    rvals = collections.defaultdict(set)
    writes = collections.Counter()
    wvals = collections.defaultdict(set)
    rpc = collections.Counter()

    def on_read(uc, access, address, size, value, user):
        for d in devs:
            if d.base <= address < d.base + d.size:
                key = (d.name, address - d.base)
                reads[key] += 1
                # UC_HOOK_MEM_READ 的 value 恒为 0，必须自己回读
                try:
                    observed = int.from_bytes(bytes(uc.mem_read(address, size)), "little")
                except Exception:
                    observed = -1
                rvals[key].add(observed)
                rpc[(d.name, address - d.base, uc.reg_read(UC_ARM_REG_PC))] += 1
                return

    def on_write(uc, access, address, size, value, user):
        for d in devs:
            if d.base <= address < d.base + d.size:
                key = (d.name, address - d.base)
                writes[key] += 1
                wvals[key].add(value if value is not None else -1)
                return

    cpu.mu.hook_add(unicorn.UC_HOOK_MEM_READ, on_read)
    cpu.mu.hook_add(unicorn.UC_HOOK_MEM_WRITE, on_write)
    stats = cpu.run(max_ins=max_ins)

    rows = []
    for key in sorted(set(reads) | set(writes)):
        name, off = key
        rv = sorted(rvals.get(key, ()))
        rows.append({
            "device": name,
            "off": "0x%03X" % off,
            "reads": reads.get(key, 0),
            "writes": writes.get(key, 0),
            "r_values": ["0x%08X" % v for v in rv[:4]],
            "r_distinct": len(rv),
            "w_values": ["0x%08X" % v for v in sorted(wvals.get(key, ()))[:4]],
            # 只读、高频、值恒定 = 典型轮询点；这类偏移必须能说出「为什么会变」
            "poll_like": reads.get(key, 0) > 100 and writes.get(key, 0) == 0
                         and len(rv) <= 1,
        })
    rows.sort(key=lambda r: -r["reads"])
    return {
        "stats": {k: stats[k] for k in ("instructions", "stop_reason", "pc",
                                        "device_writes", "console_chars")},
        "console": stats["console"][:600],
        "offsets": rows,
        "poll_like": [r for r in rows if r["poll_like"]],
        "top_sites": [{"dev": d, "off": "0x%03X" % o, "pc": "0x%08X" % p, "n": n}
                      for (d, o, p), n in rpc.most_common(10)],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="audit")
    ap.add_argument("--image", required=True)
    ap.add_argument("--max-ins", type=int, default=1000000)
    ap.add_argument("--board", default="k3ii")
    ap.add_argument("--mode", default="strict", choices=("strict", "discovery", "relaxed"))
    args = ap.parse_args(argv)
    out = audit(open(args.image, "rb").read(), args.max_ins, args.board, args.mode)
    print(json.dumps(out, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
