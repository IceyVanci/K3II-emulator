# 新对话开场 prompt（直接粘贴） · PENTAX K-3 II 固件模拟器迁移 · 2026-12-16

你接手「PENTAX K-3 II 固件模拟器」项目。工作区：`F:\gfx100s-emulator\pentax`（`pwsh`/`run_code` 默认 cwd 可能是上级 `F:\gfx100s-emulator`，请先 `Set-Location F:\gfx100s-emulator\pentax` 或给每次命令传 workdir）。

**一句话现状**：ARMv7 固件 Unicorn 模拟器，镜像零补丁；能跑冻结基线、能用固件字库/文案上屏；2026-12-16 傍晚刚做完 m44「按键正名」与 m45「真机显示路线 A：`run_ui.py --realscreen` 手册版式状态屏」。当前 HEAD 应为 `e96da66`（短），工作树干净，无窗口/无 python 进程/无 goal；上一轮用户要求「收尾，暂停」，现在这份交接用来**继续**。

**先读（按顺序，别跳）**
1. `docs/PENTAX-K3II-迁移交接-2026-12-16.md` ← 主交接文件（环境、证据、点击实验、待办、坑、命令）
2. `docs/PENTAX-K3II-当前入口-2026-12-16.md`
3. `_analysis/m44_keys_real_display.md`、`_analysis/m45_realscreen_and_clicks.md`

**先核对**：`git rev-parse HEAD` 应 `e96da66…`；`git status --porcelain` 空；`& $PY -m pytest --collect-only` 应 **500 tests collected**；若不一致，以实际为准并在回复里说明。

**用户交给你这个项目的原话（意图）**：
- 「我希望除了这个界面外能够还原真机显示。以及你能够根据分析或实际操作得到按键的正确名称」
- 「你可以使用电脑操作功能点击按键推测实际功能。三条路线你自己进行分析选择，我没有实机。自主推进任务」
- 之后「对当前任务进行收尾，整体工作暂停」。现在 = 暂停后继续。

**这一棒的第一件事**：跑 `& $PY _analysis\check_all.py`（**不要 --fast**）拿全量 500 测试的干净 summary —— 上一棒 m44/m45 之后只跑到 100% 点、没拿到 summary（详见交接 §7-1）。然后再从交接 §7 的未完成清单里挑下一项（旧 `--camera` 菜单键绑定与正名冲突、0x91/0x21 未命名、DISP↔INFO 推断、路线 A 打磨…）。

**硬纪律**
- 中文回答；数字要实测（给路径/命令/时间）；不把推断写成实测；旧结论只加更正块，不改历史；诚实边界必须显式标注。
- 镜像零补丁；宿主辅助标注；冻结基线 3,539,094 / 1,247 / 37 / 0 / Root 不许漂移。
- 解释器：`C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe`（用 DSH 的 3.12 跑不了项目）。
- 改完：`check_all --fast` 四绿（它跳过 pytest 全量；全量用不带 --fast 的 `_analysis\check_all.py`） + `_analysis\consistency_check.py`。加测试要同步 `当前入口` 与 README 里**第一个** `**N 项**`（现在 500），否则 consistency 会红。
- 每验证一步就 `git commit`，提交消息时刻用 `Get-Date` 现算；别在测试/soak 跑动中改源码；长任务用 `Start-Process` 脱管写 log（别用会随会话中断被杀的后台 job）。
- 网络：本地代理 `http://127.0.0.1:7897`（curl `-x`）；`web_search` 401 别依赖，官方手册 PDF 已在 `_analysis/refs/k-3-2.pdf`（gitignore）。
- CUA：`win.click` 对 Tk 窗口无效；要真点，用 Win32 `SetForegroundWindow(hwnd)` + `SetCursorPos` + `mouse_event`（细节见交接 §2.3 与 m45 报告 §1）。
- 用户偏好：不要无授权大量写；但这条线已授权「自主推进」，无实机、你自己选路线。

读完交接就从「先核对」开始干吧；如果你发现实际状态与交接不同，请先说明，再继续。
