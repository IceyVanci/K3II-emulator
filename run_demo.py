#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""run_demo：一条命令看完模拟器能做什么。

用法（必须用内置 Python，系统 Python 3.13 已损坏）：
    python run_demo.py             # 基线启动 + 按键探针
    python run_demo.py --fast      # 只跑基线启动

它做三件事：
  1) 从复位跑 A9 到冻结基线（3,539,094 条 / idle-wfi / 控制台 Root）；
  2) 跑按键探针（固件自己的折叠代码 + 矩阵采样）；
  3) 打印一张「能做什么 / 不能做什么」的对照表。
"""

import argparse
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
IMAGE = ROOT / '_analysis' / 'p0_image.bin'


def boot_baseline():
    from k3ii.engine.cpu import Cpu
    img = IMAGE.read_bytes()
    cpu = Cpu(img, mode='strict', with_devices=True)
    cpu.timer_enable = True
    cpu._stop_reason = ''
    cpu.run(entry=0x02000200, max_ins=3_600_000)
    text = ''
    for d in cpu.router.devices:
        if hasattr(d, 'get_text'):
            text = d.get_text()
            break
    print('  [启动] 指令数        : %d' % cpu.ins)
    print('  [启动] 定时器 tick   : %d' % cpu.timer_ticks)
    print('  [启动] 停机原因      : %s' % (cpu._stop_reason or 'max-instructions'))
    print('  [启动] 控制台输出    : %r' % text[:40])
    print('  [启动] 设备数        : %d' % len(cpu.router.devices))
    return cpu


def run_keys():
    try:
        from k3ii.cli.keys import main as keys_main
    except Exception as e:
        print('  [按键] 模块导入失败: %s' % e)
        return
    keys_main([])


def main(argv=None):
    ap = argparse.ArgumentParser(prog='run_demo')
    ap.add_argument('--fast', action='store_true', help='只跑基线启动，不跑按键探针')
    args = ap.parse_args(argv)

    if not IMAGE.exists():
        print('缺少镜像 %s' % IMAGE)
        print('提示：镜像不进 git（.gitignore 排除 *.bin），需自行放回该路径。')
        return 2

    print('=== 1. A9 冻结点启动 ===')
    boot_baseline()

    if not args.fast:
        print('')
        print('=== 2. 按键探针（固件自己的折叠/采样代码）===')
        run_keys()

    print('')
    print('=== 3. 能力对照 ===')
    print('  能 : 固件从复位跑到稳态；内核调度/等待/事件机制已验证正确')
    print('  能 : 按键的折叠代码由固件自己执行（零固件补丁）')
    print('  不能: 按键采样位于 C-Core，自然启动跑不到（靠 host 探针驱动）')
    print('  不能: 屏显 —— 显示任务的句柄 105/106/107 从未收到任何事件')
    print('  不能: 第二核在 0x40008120 跑飞')
    print('')
    print('详见 docs/PENTAX-K3II-缺失项总表-2026-12-05.md 与 docs/PENTAX-K3II-下一阶段方案-v7.0-2026-12-05.md')
    return 0


if __name__ == '__main__':
    sys.exit(main())
