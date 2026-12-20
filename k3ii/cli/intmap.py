"""intmap：导出运行期的中断派发表，判断「哪些中断号真的装了处理函数」。

## 走过的弯路（必须写在这里）

早期版本读错了表：它把 [0x02152224] 的值 0x40308328 当成了派发表基址。
实际上 0x02151C00 的指令是

    02151C00  ldr ip, [pc, #0x620]   ; ip = *(0x02151C08 + 0x620) = *(0x02152228)
    02151C04  ldr r0, [ip]           ; r0 = *(0x40308118)

也就是说基址要**两级间接**：先读 0x40308118，得到真正的表基址（运行期 0x409F2808）。
读错表之后得到过一张「irq 0/2/4/6 -> USIO」的映射，**那张是错的，已作废**。

## 真正的结构

    表基址 = [[0x022F3528 处的字面量]]，运行期 = 0x409F2808
    记录   = 基址 + (中断号 + 0x20) * 64
    记录+0x04 = 指向镜像里的分支槽：0x022F3524 + 中断号*4

分支槽是一条 ARM B 指令。**驱动注册中断时会改写这条 B 的偏移量**，
所以「当前这个号有没有人用」= 它的 B 目标是否还等于默认值。

这是本项目里判断中断注册状态唯一可靠的方法。
"""

import argparse
import json
import sys

from ..engine.cpu import Cpu

# 两级间接：这个字面量指向一个 RAM 变量，变量里才是表基址
BASE_PTR_LITERAL = 0x02152228
BRANCH_TABLE = 0x022F3524
STRIDE = 64
IDX_BASE = 0x20
MAX_IRQ = 0x400


def _u32(uc, addr):
    try:
        return int.from_bytes(bytes(uc.mem_read(addr, 4)), "little")
    except Exception:
        return None


def branch_target(uc, addr):
    """把一条 ARM B 指令解析成目标地址；不是 B 就返回 None。"""
    w = _u32(uc, addr)
    if w is None or (w >> 24) != 0xEA:
        return None
    off = w & 0xFFFFFF
    if off & 0x800000:
        off -= 0x1000000
    return (addr + 8 + off * 4) & 0xFFFFFFFF


def collect(image: bytes, max_ins: int = 4_000_000, board_name: str = "k3ii",
            mode: str = "discovery") -> dict:
    cpu = Cpu(image, mode=mode, with_devices=True, board_name=board_name)
    stats = cpu.run(max_ins=max_ins)

    base_ptr = _u32(cpu.mu, BASE_PTR_LITERAL)
    table = _u32(cpu.mu, base_ptr) if base_ptr else None
    default = branch_target(cpu.mu, BRANCH_TABLE)

    out = {
        "instructions": stats["instructions"],
        "stop_reason": stats["stop_reason"],
        "base_ptr_literal": "0x%08X" % BASE_PTR_LITERAL,
        "base_ptr_value": "0x%08X" % base_ptr if base_ptr else None,
        "table_base": "0x%08X" % table if table else None,
        "default_target": "0x%08X" % default if default else None,
        "interrupts": [],
        "installed": [],
    }
    if not table:
        out["note"] = "派发表基址还没被赋值（跑得不够远）"
        return out

    for irq in range(MAX_IRQ):
        rec = table + (IDX_BASE + irq) * STRIDE
        slot = BRANCH_TABLE + irq * 4
        tgt = branch_target(cpu.mu, slot)
        if tgt is None:
            continue
        installed = (tgt != default)
        row = {
            "irq": irq,
            "record": "0x%08X" % rec,
            "slot": "0x%08X" % slot,
            "target": "0x%08X" % tgt,
            "installed": installed,
        }
        out["interrupts"].append(row)
        if installed:
            out["installed"].append(irq)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="intmap")
    ap.add_argument("--image", required=True)
    ap.add_argument("--max-ins", type=int, default=4000000)
    ap.add_argument("--board", default="k3ii")
    ap.add_argument("--mode", default="discovery",
                    choices=("strict", "discovery", "relaxed"))
    ap.add_argument("--json")
    args = ap.parse_args(argv)

    out = collect(open(args.image, "rb").read(), args.max_ins, args.board, args.mode)
    if args.json:
        with open(args.json, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(out, fh, indent=1, ensure_ascii=False)
    print(json.dumps({k: out[k] for k in ("instructions", "stop_reason", "table_base",
                                          "default_target", "installed")},
                     indent=2, ensure_ascii=False))
    print("有分支槽的中断号数: %d / %d" % (len(out["interrupts"]), MAX_IRQ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
