#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""run_demo：一条命令看完模拟器能做什么。

用法（必须用内置 Python，系统 Python 3.13 已损坏）：
    python run_demo.py             # 基线启动 + 按键探针 + 屏幕探针
    python run_demo.py --fast      # 只跑基线启动
    python run_demo.py --screen    # 基线启动 + 屏幕探针（出 PNG）

它做四件事：
  1) 从复位跑 A9 到冻结基线（3,539,094 条 / idle-wfi / 控制台 Root）；
  2) 跑按键探针（固件自己的折叠代码 + 矩阵采样）；
  3) 跑屏幕探针（把一帧合成描述块交给固件自己的上传函数，落进 DPU 并导出 PNG）；
  4) 打印一张「能做什么 / 不能做什么」的对照表。
"""

import argparse
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
IMAGE = ROOT / "_analysis" / "p0_image.bin"
PNG = ROOT / "_analysis" / "dpu_frame.png"


def boot_baseline():
    from k3ii.engine.cpu import Cpu
    img = IMAGE.read_bytes()
    cpu = Cpu(img, mode="strict", with_devices=True)
    cpu.timer_enable = True
    cpu._stop_reason = ""
    cpu.run(entry=0x02000200, max_ins=3_600_000)
    text = ""
    for d in cpu.router.devices:
        if hasattr(d, "get_text"):
            text = d.get_text()
            break
    print("  [启动] 指令数        : %d" % cpu.ins)
    print("  [启动] 定时器 tick   : %d" % cpu.timer_ticks)
    print("  [启动] 停机原因      : %s" % (cpu._stop_reason or "max-instructions"))
    print("  [启动] 控制台输出    : %r" % text[:40])
    print("  [启动] 设备数        : %d" % len(cpu.router.devices))
    return cpu


def run_keys():
    try:
        from k3ii.cli.keys import main as keys_main
    except Exception as e:
        print("  [按键] 模块导入失败: %s" % e)
        return
    keys_main([])


def run_screen(cpu):
    """把一帧合成描述块交给固件自己的上传函数 0x024F4D14，导出 DPU 捕获图。"""
    from k3ii.host.display import DisplayProbe
    probe = DisplayProbe(cpu)
    r = probe.push(4, 2)
    probe.dpu.finalize()
    print("  [屏幕] 调用固件上传函数 0x024F4D14 : 返回=%s，执行 %d 条（不计入基线）"
          % (r["returned"], r["instructions"]))
    print("  [屏幕] 提交寄存器 0x2080001C       : 0x%08X（期望 0x%08X）"
          % (r["commit"], r["commit_expected"]))
    print("  [屏幕] 层窗口上传写                : %d 条，字节展开写 %d 条，帧 %d 个"
          % (r["hits"], r["expand_writes"], r["frames"]))
    if not r["frames"]:
        print("  [屏幕] 没捕获到帧，跳过导图")
        return
    w, h = probe.render_png(PNG, 0, scale=4)
    print("  [屏幕] 已导出调试图                : %s（%d x %d，灰度）"
          % (PNG.relative_to(ROOT), w, h))
    print("  [屏幕] 注意：窗口语义未定，这是可视化调试图，不是屏幕截图")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_demo")
    ap.add_argument("--fast", action="store_true", help="只跑基线启动")
    ap.add_argument("--screen", action="store_true", help="基线启动 + 屏幕探针（出 PNG）")
    args = ap.parse_args(argv)

    if not IMAGE.exists():
        print("缺少镜像 %s" % IMAGE)
        print("提示：镜像不进 git（.gitignore 排除 *.bin），需自行放回该路径。")
        return 2

    print("=== 1. A9 冻结点启动 ===")
    cpu = boot_baseline()

    if args.screen:
        print("")
        print("=== 2. 屏幕探针（固件自己的层上传函数，零固件补丁）===")
        run_screen(cpu)
    elif not args.fast:
        print("")
        print("=== 2. 按键探针（固件自己的折叠/采样代码）===")
        run_keys()
        print("")
        print("=== 3. 屏幕探针（固件自己的层上传函数，零固件补丁）===")
        run_screen(cpu)

    print("")
    print("=== 能力对照 ===")
    print("  能 : 固件从复位跑到稳态；内核调度/等待/事件机制已验证正确")
    print("  能 : 按键的折叠代码由固件自己执行（零固件补丁）")
    print("  能 : 显示链路（层上传函数 -> 显示控制器 -> 帧捕获）已闭合，可导出调试图")
    print("  不能: 屏显的自然帧 —— 帧生产者未跑起来（显示任务收不到事件，缺项总表 D 条目）")
    print("  不能: 按键采样位于 C-Core，自然启动跑不到（靠 host 探针驱动）")
    print("  不能: 第二核在 0x40008120 跑飞")
    print("")
    print("详见 docs/PENTAX-K3II-缺失项总表-2026-12-05.md 与 docs/PENTAX-K3II-方向评估-v8.0-2026-12-05.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
