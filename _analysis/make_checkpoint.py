# -*- coding: utf-8 -*-
"""make_checkpoint：重新生成 _checkpoints/boot.k3s（显示上电演示的前置条件）。

为什么需要它：
  * 显示任务要到 tick≈11238 才批量创建（那时 84 个任务一起被启动），
    全新启动 3.6M 条（≈35 tick）根本走不到那一刻；
  * 所以 `python run_demo.py --bringup` 与 tests/test_display_bringup.py 都依赖这个检查点；
  * 检查点不进 git（_checkpoints/ 被忽略），换机器要重新生成。

做法（与历史上生成该文件的方式一致）：
  严格模式 + 开设备 + 开写页跟踪 + 定时器自由运行，跑到 1.14e9 条，然后 S.save/S.write。

用法：
    python _analysis/make_checkpoint.py            # 默认 1.14e9 条（约 30–60 分钟）
    python _analysis/make_checkpoint.py --ins 200000000   # 想快一点时用（可能还没有显示任务）

验收：跑完后 python run_demo.py --bringup 应当打印五步返回 0、提交 1 次、帧 1 个。
"""
import argparse
import os
import pathlib
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
if root not in sys.path:
    sys.path.insert(0, root)

from k3ii.engine.cpu import Cpu
from k3ii.engine import snapshot as S

IMG = os.path.join(here, 'p0_image.bin')
OUT = os.path.join(root, '_checkpoints', 'boot.k3s')
DEFAULT_INS = 1_140_000_000


def main(argv=None):
    ap = argparse.ArgumentParser(prog='make_checkpoint')
    ap.add_argument('--ins', type=int, default=DEFAULT_INS, help='跑到多少条（默认 1.14e9）')
    ap.add_argument('--out', default=OUT, help='输出路径（默认 _checkpoints/boot.k3s）')
    args = ap.parse_args(argv)

    if not os.path.exists(IMG):
        print('缺少镜像 %s' % IMG)
        return 2
    img = open(IMG, 'rb').read()
    os.makedirs(os.path.dirname(args.out), exist_ok=True)

    print('1) 严格模式启动并跑到 %d 条（定时器自由运行）...' % args.ins, flush=True)
    t0 = time.time()
    cpu = Cpu(img, mode='strict', with_devices=True, track_pages=True)
    cpu.timer_enable = True
    st = cpu.run(max_ins=args.ins)
    t1 = time.time()
    print('   完成：ins=%d ticks=%d stop=%s 用时 %.1f s'
          % (cpu.ins, cpu.timer_ticks, st.get('stop_reason'), t1 - t0), flush=True)

    print('2) 保存快照...', flush=True)
    snap = S.save(cpu, label='boot-complete')
    n = S.write(args.out, snap)
    t2 = time.time()
    print('   %s  %.2f MB  用时 %.1f s' % (args.out, n / 1048576.0, t2 - t1), flush=True)

    print('3) 自证：恢复一次并比对...', flush=True)
    cpu2, sec = S.restore(img, S.read(args.out), mode='strict', with_devices=True)
    diff = S.verify(cpu2, snap)
    print('   恢复用时 %.2f s，差异 %d 项' % (sec, len(diff)), flush=True)
    print('' if not diff else '   [WARN] 快照自证有差异，请检查')
    print('验收：python run_demo.py --bringup 应打印五步返回 0、提交 1 次、帧 1 个。')
    return 0 if not diff else 1


if __name__ == '__main__':
    sys.exit(main())
