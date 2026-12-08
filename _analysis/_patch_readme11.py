import io, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
p = 'README.md'
ls = io.open(p, encoding='utf-8').read().split(chr(10))
idx = None
for i, ln in enumerate(ls):
    if ln.startswith('## 1. 这个工作区是什么'):
        idx = i; break
assert idx is not None, '锚点缺失'
new = [
    "## 0.5 虚拟界面（`run_ui.py`）",
    "",
    "```bash",
    "python run_ui.py                 # 有检查点：屏幕区显示**固件自己上传的一帧**",
    "python run_ui.py --cold          # 冷启动：只有状态面板（会明确标注「固件尚未绘制」）",
    "python run_ui.py --no-capture    # 打开窗口但不自动抓帧",
    "```",
    "",
    "窗口 = 屏幕画布 + 6 个虚拟按键（AF / S1 / S2 / KEY8F / KEY90 / KEY91）+ 状态栏。",
    "",
    "* 按键点击走**固件自己的折叠代码**（`0x0209C72x` 快路径），状态栏出现 `keys=dirty` 即表示已触发；",
    "* 抓帧前会自动用检查点恢复一次（约 1.4 s）—— 因为折叠会让调度器停摆，详见 [实施计划 v11.0](docs/PENTAX-K3II-三阶段实施计划-v11.0-2026-12-09.md) §8.4；",
    "* 代码：`k3ii/ui/`（`layout` 纯函数 / `session` 会话线程 / `input` 按键 / `screen` 屏幕源 / `app` 窗口）。",
    "",
    "---",
    "",
]
ls = ls[:idx] + new + ls[idx:]
io.open(p, 'w', encoding='utf-8', newline='').write(chr(10).join(ls))
print('README 行数 %d' % len(ls))
