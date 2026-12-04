# -*- coding: utf-8 -*-
"""标准运行轮廓（profile）—— 本项目的「实验条件」入口。

为什么要有这个文件（采纳 2026-12-04 外部审计的第 6 条意见）
    此前每个分析脚本都自己拼 Cpu 参数，于是同一句结论在不同脚本里可能对应不同的
    定时器/中断/起点设置，事后无法复现。从 2026-12-05 起，**任何结论必须标明它出自哪个轮廓**，
    而轮廓只在这里定义。

四个轮廓（名字固定，不要新增同义写法）
    P-cold    复位起跑、定时器关。用来量「严格基线」五项（见 _analysis/verify_all.py）。
    P-tick    复位起跑、定时器开、tick 用 IRQ 29。启动推进、批量派发、稳态轮询都看这个。
    P-irq     复位起跑、定时器关、按指令数注入单个外部中断。按键/单事件响应用这个。
    P-resume  从检查点续跑。快，但它内含约 1.14e9 条指令与 11,399 个 tick 的历史，
              **不能当成「刚启动」**，只能用来观察稳态。

用法
    py _analysis/profiles.py --list
    py _analysis/profiles.py P-cold            # 建立并跑完，打印摘要
    from profiles import build, run            # 在别的分析脚本里复用
"""
import argparse
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

IMAGE = os.path.join(HERE, "p0_image.bin")
CHECKPOINT = os.path.join(ROOT, "_checkpoints", "boot.k3s")
RESET_ENTRY = 0x02000200

# 轮廓定义。字段含义：
#   start         "reset" | "checkpoint"
#   timer         是否让定时器模型自由运行
#   timer_irq     定时器用哪条中断线（29 = 实测；27 是配置块里的常量，会丢掉时间基）
#   irq_period    按指令数注入中断的周期（0 = 不注入）
#   irq_number    注入的单中断号
#   ins           跑到多少条指令停下（绝对指令数；"checkpoint" 起点会自动加上检查点的 ins）
PROFILES = {
    "P-cold": {
        "start": "reset", "timer": False, "timer_irq": 29,
        "irq_period": 0, "irq_number": 0, "ins": 4_000_000,
        "note": "复位 + 定时器关：严格控制台只有 6 个字符 'Root\\r\\n'",
    },
    "P-tick": {
        "start": "reset", "timer": True, "timer_irq": 29,
        "irq_period": 0, "irq_number": 0, "ins": 1_150_000_000,
        "note": "复位 + 定时器开 + IRQ29：tick 11238–11242 批量启动 84 个任务",
    },
    "P-irq": {
        "start": "reset", "timer": False, "timer_irq": 29,
        "irq_period": 200_000, "irq_number": 29, "ins": 20_000_000,
        "note": "按指令数注入单中断：用在按键/单事件响应类实验",
    },
    "P-resume": {
        "start": "checkpoint", "timer": True, "timer_irq": 29,
        "irq_period": 0, "irq_number": 0, "ins": 5_000_000,
        "note": "从 _checkpoints/boot.k3s 续跑（内含 1.14e9 条历史，不可当刚启动）",
    },
}


def build(name: str, with_devices: bool = True, mode: str = "strict"):
    """按轮廓建立 Cpu，返回 (cpu, profile)。不执行。"""
    from k3ii.engine.cpu import Cpu
    from k3ii.engine import snapshot as S

    if name not in PROFILES:
        raise KeyError("未知轮廓 %r；可选 %s" % (name, sorted(PROFILES)))
    prof = dict(PROFILES[name])
    if prof["start"] == "checkpoint":
        image = open(IMAGE, "rb").read()
        cpu, _ = S.restore(image, S.read(CHECKPOINT), mode=mode, with_devices=with_devices)
    else:
        cpu = Cpu(open(IMAGE, "rb").read(), mode=mode, with_devices=with_devices)
    cpu.timer_enable = bool(prof["timer"])
    cpu.timer_irq = prof["timer_irq"]
    cpu.irq_period = prof["irq_period"]
    cpu.irq_number = prof["irq_number"]
    cpu.irq_start = cpu.ins + 500_000        # 派发表填好之后再开始注入
    return cpu, prof


def run(name: str, with_devices: bool = True, mode: str = "strict") -> dict:
    """按轮廓跑到位，返回带轮廓标注的摘要。"""
    from unicorn.arm_const import UC_ARM_REG_PC

    cpu, prof = build(name, with_devices=with_devices, mode=mode)
    target = cpu.ins + int(prof["ins"])
    entry = RESET_ENTRY if prof["start"] == "reset" else cpu.mu.reg_read(UC_ARM_REG_PC)
    cpu._stop_reason = ""
    guard = 0
    while cpu.ins < target:
        guard += 1
        if guard > 64:
            cpu._stop_reason = cpu._stop_reason or "guard"
            break
        cpu._stop_reason = ""
        cpu.run(entry=entry, max_ins=target)
        entry = cpu.mu.reg_read(UC_ARM_REG_PC)
        if cpu._stop_reason in ("uc-error", "strict-unknown-access",
                                "strict-noexec", "max-instructions", "guard"):
            break
        if cpu._stop_reason == "idle-wfi":
            break
        # 检查点续跑：定时器关时 WFI 会真的停住，用它自己的原因收尾
        if cpu.timer_enable is False and cpu._stop_reason:
            break
    uart = ""
    for d in cpu.router.devices:
        if hasattr(d, "get_text"):
            uart = d.get_text()
            break
    tb, st = 0x409F8008, 0xF0
    dist = {}
    for s in range(96):
        try:
            v = int.from_bytes(bytes(cpu.mu.mem_read(tb + s * st + 0x3B, 1)), "little")
        except Exception:
            break
        dist[v] = dist.get(v, 0) + 1
    return {
        "profile": name,
        "note": prof["note"],
        "start": prof["start"],
        "timer": prof["timer"],
        "timer_irq": prof["timer_irq"],
        "instructions": cpu.ins,
        "ticks": cpu.timer_ticks,
        "irqs_taken": cpu.irqs_taken,
        "console": uart[:120],
        "console_chars": len(uart),
        "tcb_states": dict(sorted(dist.items())),
        "device_writes": cpu.router.writes,
        "stop_reason": cpu._stop_reason or "max-instructions",
        "_cpu": cpu,          # 需要继续观察时用；序列化前请丢掉
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="标准运行轮廓")
    ap.add_argument("profile", nargs="?", help="轮廓名（P-cold / P-tick / P-irq / P-resume）")
    ap.add_argument("--list", action="store_true", help="只列出轮廓")
    args = ap.parse_args(argv)
    if args.list or not args.profile:
        for k, v in PROFILES.items():
            print("%-9s start=%-10s timer=%-5s irq=%d/%d ins=%d"
                  % (k, v["start"], v["timer"], v["timer_irq"], v["irq_period"], v["ins"]))
            print("          %s" % v["note"])
        return 0
    r = run(args.profile)
    r.pop("_cpu", None)
    for k in ("profile", "note", "instructions", "ticks", "irqs_taken",
              "console_chars", "console", "tcb_states", "device_writes", "stop_reason"):
        print("  %-14s %s" % (k, r[k]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
