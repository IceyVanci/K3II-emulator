import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
p = 'README.md'
ls = io.open(p, encoding='utf-8').read().split(chr(10))
idx = None
for i, ln in enumerate(ls):
    if ln.startswith('## 1. 这个工作区是什么'):
        idx = i; break
assert idx is not None, '锚点没找到'
new = [
    "## 0. 检查点（`--bringup` 与显示回归的前置条件）",
    "",
    "```bash",
    "python _analysis/make_checkpoint.py     # 严格模式跑到 1.14e9 条后保存 _checkpoints/boot.k3s（约 30–60 分钟）",
    "```",
    "",
    "为什么需要：**显示任务要到 tick≈11238 才批量创建**（84 个任务一起启动），全新启动 3.6M 条（≈35 tick）",
    "根本走不到那一刻；实测在没有检查点的全新启动上投递显示事件后，pump `0x024F4ABC` 命中 0。",
    "检查点不进 git（`_checkpoints/` 被忽略），换机器必须重新生成。没有检查点时 `run_demo.py --bringup` 会给出提示并以退出码 3 结束。",
    "",
    "对外收口文档：[技术报告](docs/PENTAX-K3II-技术报告-2026-12-08.md)（目标、已达成项、显示栈五层图、地址索引、未解问题）；",
    "过程记录：[自主推进记录](docs/PENTAX-K3II-自主推进记录-2026-12-05.md)。",
    "",
    "---",
    "",
]
ls = ls[:idx] + new + ls[idx:]
io.open(p, 'w', encoding='utf-8', newline='').write(chr(10).join(ls))
print('README 行数 %d' % len(ls))
