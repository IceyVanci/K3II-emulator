# m110 独立复核 · v35.0 Phase C1（宿主视口纯逻辑 + 工作区/DPI 诊断）· reviewer-v35-c1

- 复核对象：`d8cf23c`（v35.0 Phase C1）相对父提交 `aab963a`（Phase B 收口），9 文件 +582/−4：`k3ii/ui/viewport.py`（+266）、`run_ui.py`（+20）、`tests/test_ui_viewport.py`（+195）、`README.md`（+2/−1）、`_analysis/m110_v35_c1_viewport.md`（+53）及 4 份 v35 docs 增量。
- 范围：`k3ii/ui/viewport.py`、`run_ui.py` 的 `--ui-info/--sim-workarea` 接线、`tests/test_ui_viewport.py`、`_analysis/m110_v35_c1_viewport.md`、README/docs v35 增量；为核实接线，只读查看了 `k3ii/ui/__init__.py`、`k3ii/ui/input.py`、`k3ii/ui/screen.py`、`k3ii/ui/session.py`、`k3ii/host/__init__.py`、`k3ii/host/keypad.py` 等导入链。
- 方式：静态 `git diff/show` + 源码精读 + 只读小探针（Python 3.13.12，`-B`，无脚本落盘；含纯函数探针、`--ui-info` 子进程探针、带 `sys.addaudithook` 的 `run_ui.main(['--ui-info', ...])` 导入/打开文件探针）。**未跑 pytest、未跑全量 gate、未跑 Tk 视觉/点击 smoke**；按 lead 要求不启动重任务。AST 静态复核：全仓 `def test_` **643**，`tests/test_ui_viewport.py` 9 个；m108 的 19 个 focused 文件静态和 156，加 viewport 9 = **165**（与作者口径一致；实跑耗时/通过数未独立复跑）。
- 审查基准：路径相对 `pentax/` 仓库根；行号对 `d8cf23c`。工作树中另有并发 C2 的未跟踪 `k3ii/ui/panel_layout.py`（不是本提交内容，不在复核范围，也不是本复核写出的文件）。
- **探针副作用披露**：为确认空参数 `--sim-workarea=` 的边界，我运行了孤立 `--sim-workarea=`（无 `--ui-info`）子进程；因下述 Minor m2 它落入正常启动分支，运行约 30s 后由 `subprocess.run(..., timeout=30)` 超时终止，并刷新了 ignored 的 `_analysis/frame_ui.png`（29324B，01:33:01）。已核对：`git status` 无 tracked 修改、无新增非预期 untracked 文件、无残留 python 进程（除复核开始前 01:30:32 已存在的 4 个 gate 进程）。此后未再运行任何非 `--ui-info` 的 `run_ui`/Tk 路径。

## 0. 结论（先看这里）

| 级别 | 数量 | 摘要 |
|---|---:|---|
| **Blocker** | **0** | 未发现阻断问题。 |
| **Major** | **2** | **M1 视口逻辑忽略 `MAIN_CHROME[0]`（宽 16）→ 声明的 full 边界 1050×1349 与 fit 宽度错误（必修，C2 接入前）**；**M2 `--ui-info` 经 `k3ii.ui` 包初始化实际加载 `unicorn`/EmulatorSession 等模块，与 m110「在导入 EmulatorSession 前/不加载引擎」不符，AST/CLI 测试未覆盖（需解耦或更正口径+补运行时断言）**。 |
| Minor | 6 | m1 clamp「能放进工作区但放不下双留白」时仍越界；m2 空 `--sim-workarea=` 被当未提供（`--ui-info` 静默当真；孤立时误入正常启动）；m3 文档把尚不存在的 `--ui-scale` CLI 说成「仅解析未应用」；m4 `normalize_work_area`/chrome/margin 校验漏洞；m5 CLI 测试未真正验证「不依赖镜像/检查点/无 Tk/引擎」；m6 测试写死本机 96DPI=1.0，HiDPI/C2 后易脆。 |
| Nit | 5 | N1 m110 的 `UI_SCALE_RANGE` 常量不存在；N2 回退默认屏/工作区在 JSON 中仍 `simulated:false` 无法区分；N3 `get_work_area` 320×240 下限未文档化；N4 `resolve_ui_scale` 隐式两位舍入/NaN 报错文案；N5 README「657 项全绿」早于 C1 最终 gate 收据。 |

**核心结论**：Win32 调用（RECT 字段 `c_long`、`SystemParametersInfoW` 的 argtypes/restype、`GetDpiForSystem` 原型、只读与失败回退）静态与实机探针均正确；`--ui-info` 在正常非空参数下确实不导入 TkApp、不启动/实例化 EmulatorSession、不检查/不读取镜像与检查点、不建窗、不写文件、不碰固件；9 个新测试真实有断言且计数/静态和一致；文档总体如实标注「C1 未接入真实布局、未应用 Tk scaling、模拟不等价真实 DPI 屏、未发布/未改固件」。**但 M1 的错误边界被测试与 m110 锁死，M2 的导入链与 m110 口径直接冲突，须在 C2 前处理。**

## 1. Major（必修 / 需明确处置）

### M1 [Major·必修] `MAIN_CHROME=(16,40)` 的宽度 16 在 `classify_viewport`/`fit_main_size` 中完全未用 → full 边界 1050×1349 错误、fit 在窄工作区宽了 16px

- 位置：`k3ii/ui/viewport.py:20`（`MAIN_CHROME = (16, 40)  # 估算：窗口边框+标题栏余量（宽 16，高 40）`）、`:162-169`（`classify_viewport`）、`:172-180`（`fit_main_size`）；被 `tests/test_ui_viewport.py:18-22`、`:37-51`、`_analysis/m110_v35_c1_viewport.md:31`、`docs/PENTAX-K3II-当前入口-v35.0-2026-12-20.md:61,63` 复述锁定。
- 问题：两处都只取 `ch = int(tuple(chrome)[1])`（高度），`chrome[0]=16` **从未读取**：
  - `classify_viewport` 宽度条件为 `dw + 2*m <= w`，没有 `+ 16`；按声明的 `chrome=(16,40)`、`margin=8`，放得下客户区 1034×1293 + 窗框(16×40) + 留白(16×16) 的真实 full 宽度应为 **1034+16+16 = 1066**（高度仍 1293+40+16=1349），不是 1050。
  - `fit_main_size` 为 `max_w = max(1, w - 2*m)`，也没有扣 `cw=16`。
- 只读探针实测（本机 3.13）：
  - `classify_viewport((0,0,1050,1349)) == 'full'`、`1065×1349 == 'full'`（应为 compact，直到 1066×1349 才 full）；`fit_main_size((0,0,1050,1349)) == (1034,1293)`，客户区 1034 + 声明窗框宽 16 = 外框 1050，再加两侧留白 16 需 **1066**，在 1050 工作区内必溢出/零留白。
  - `fit_main_size((0,0,1024,768)) == (1008,712)`（漏扣 16；含窗框应为 992×712）；`800×600 -> (784,544)`（应 768×544）；`320×240 -> (304,184)`（应 288×184）。即所有受宽度约束的 compact 工作区 fit 宽度都大 16px；C2 若按 fit 结果摆窗并留 margin，右边缘会超出工作区约 16px。
  - 测试 `tests/test_ui_viewport.py:19` 注释「full 边界：宽 ≥ 1034+2×8=1050」及 `:48` 的循环断言 `w + 2m <= work[0]` 把错误公式当成正确期望；`:41-44` 的 `(1008,712)/(784,544)` 同样少扣 16。
- 影响：C1 是 C2 的几何基础；按现状接入，在 1040–1065 宽工作区会被误判 full，在更窄（<1066）工作区 fit 宽度多出 16px，直接破坏「窗口完整落在工作区」的 C2 目标。未接入前无现有窗口回归，故不是 Blocker；但属核心纯逻辑错误，**C2 前必修**。
- 建议修法：
  1. 统一校验/读取 `(cw, ch)`（见 m4）：`full = (dw + cw + 2*m <= w) and (dh + ch + 2*m <= h)`；`max_w = max(1, w - cw - 2*m)`，`max_h = max(1, h - ch - 2*m)`。
  2. 同步修正测试期望：full 边界改 **1066×1349**，`1065×1349` 与 `1066×1348` 为 compact；fit 例改为 1024×768→(992,712)、800×600→(768,544)、320×240→(288,184)、1050×1349→(1018,1293)；循环断言改为 `w + cw + 2m <= work[0]`。
  3. 同步 m110 §3、入口 §5/验收表里的「full 边界 1050×1349」「按工作区-窗框-留白夹取」表述。若产品决定刻意不计横向窗框（仅以 2×8 留白覆盖），则必须把 `MAIN_CHROME` 改为只表示高度/将宽置 0 并改注释与文档，不能保留「宽 16」又不用；从 C2「窗口 wholly in work」目标看，建议按上面计入 `cw`。
  4. C2 注意：`fit_main_size` 返回的是**客户区**，`clamp_point` 接收的 w/h 是整窗尺寸；接入时须以 `client + chrome` 作为 clamp/outer 尺寸（或统一提供 outer rect 助手），否则即使修了 `fit` 仍会漏算窗框。另注：README 记录本机实测外框 1036×1325、客户区 1034×1293，实际增减为 2×32，与估算 (16,40) 不同；C2 最好用 `winfo_rootx()-winfo_x()` 等实测 chrome 或明确固定口径。

### M2 [Major·必修/需明确处置] `--ui-info` 经 `k3ii.ui` 包初始化实际加载 `unicorn`、`EmulatorSession` 等模块；m110 称「在导入 EmulatorSession 前/不加载引擎」不成立，AST 测试与 CLI 黄金测试均未覆盖导入链

- 位置：`run_ui.py:163-164`（`from k3ii.ui.viewport import ...`）；`k3ii/ui/__init__.py:11-16`（导入 `.input`/`.screen`/`.session`）；`k3ii/ui/input.py:18`（`from ..host import keypad`）；`k3ii/host/__init__.py:3-5`（keypad/lvdrive/probe）；`k3ii/host/keypad.py:48`（`from unicorn.arm_const import ...`）；`k3ii/ui/screen.py:16`（`from ..host.display_bringup import DisplayBringup` → `k3ii.devices.dpu`/`k3ii.bus.device`）。口径见 `_analysis/m110_v35_c1_viewport.md:25`：「在导入 TkApp/EmulatorSession、检查镜像之前处理；不建窗、不加载引擎/镜像」；测试见 `tests/test_ui_viewport.py:152-163`、`:166-195`。
- 只读探针（`sys.addaudithook` + 进程内 `run_ui.main(['--ui-info','--sim-workarea','1366x728'])`，与子进程 `run_ui.py --ui-info` 行为一致）：
  - 实际已进入 `sys.modules`：`k3ii.ui.session`（**EmulatorSession 类所在模块已导入**）、`k3ii.ui.input`、`k3ii.ui.screen`、`k3ii.host.keypad`/`lvdrive`/`probe`、`k3ii.host.display*`、`k3ii.devices.dpu`、`k3ii.bus.device`、**`unicorn`**（含 `unicorn.arm_const` 等 13 个 unicorn 模块）。
  - 未加载：`k3ii.ui.app`/TkApp、`tkinter`、`PIL`、`k3ii.engine` 包；未实例化 `EmulatorSession`、未 `start()/boot()`；无 `open` 事件涉及 `p0_image.bin`/`boot.k3s`/`frame_*.png`/任何非 `.py/.pyc/.pyd/.dll` 文件（即确实未读镜像/检查点、未写产物）。
  - 因此：commit/入口文档所说「在导入 TkApp/启动引擎/检查镜像前」在「TkApp 未导入、引擎未启动、镜像未检查」意义上是真的；但 m110:25 明写「在导入 … EmulatorSession … 之前」为**假**（类所在模块已导入），「不加载引擎」若指仓库 `k3ii.engine` 则确实未加载，若指模拟器引擎依赖则 `unicorn` 原生绑定已加载。
- 影响：
  1. 口径/证据不诚实：m110 把 `--ui-info` 描述成纯 stdlib/无引擎预检，但实际它依赖 `unicorn` 可导入；在缺/坏 unicorn 的打包环境里 `--ui-info` 会先 ImportError，恰好失去「启动预检/诊断」用途（m109 曾把 `--ui-info` 设想为 C4 打包冒烟）。
  2. 自证循环盲区：`tests/test_ui_viewport.py:152-163` 的 AST 只解析 `viewport.py` 源文件，当然看不到 Python 导入子模块必先执行父包 `k3ii/ui/__init__.py`；测试名/文档因此给出过强的「无 Tk/引擎导入」信号。
- 去留判断：C1 的 `viewport.py` 本体确实只 import `ctypes/math/os/sys`（静态真）；问题在 `--ui-info` 的包导入链与文档/测试口径。当前功能在本机可用、无固件/文件副作用，故不是 Blocker。
- 建议修法（二选一，建议先做 1 再做 2）：
  1. **若要保留「无引擎/纯预检」承诺**：让 `k3ii/ui/__init__.py` 惰性导出（PEP 562 `__getattr__`，不再在包初始化时导入 input/screen/session），或把 `viewport.py` 移到轻量包（如 `k3ii/viewport.py`，`k3ii/__init__.py` 仅版本号）；`run_ui` 改从轻量路径导入。注意现有代码可能依赖 `from k3ii.ui import ...`，需用惰性导出或加回归。
  2. **若接受包初始化耦合**：把 m110:25 改为「未导入 TkApp、未实例化/启动 EmulatorSession、未检查/读取镜像与检查点；包初始化会导入 `k3ii.ui.session/input/screen` 与 `unicorn` 等模块（不启动、不读盘）」；同步入口/验收的「无 Tk/PIL/unicorn/固件导入」措辞限定为「`viewport.py` 文件本身」，并在 `test_viewport_module_has_no_tk_or_firmware_imports` 之外加**运行时**断言（子进程 `sys.addaudithook`/`sys.modules`：无 TkApp/tkinter/PIL、无镜像/检查点 open；若未解耦则显式记录 unicorn 允许加载）。

## 2. Minor（建议修，不单独阻塞 C1）

### m1 [Minor] `clamp_point` 在「窗口能放进工作区、但放不下两侧留白」时仍贴 `left+margin`，右/下边缘越出工作区

- 位置：`k3ii/ui/viewport.py:183-197`，尤其 `:189-196`（`if w + 2*m <= ww: ... else: x = l + m`，y 同）；测试 `tests/test_ui_viewport.py:83-99` 只覆盖「正常放得下」与「窗口远大于工作区」两种，未覆盖中间带。
- 原因：当 `ww - m < w <= ww`（或高度同理）时窗口本身能放进工作区，只是放不下完整 2×margin；`else` 仍返回 `x=l+m`，于是 `x+w > l+ww`。
- 只读探针：`clamp_point(-100,-100,1358,700,(0,0,1366,728),margin=8)` → x=8、right=1366（OK）；把宽改为 **1359** → x=8、right=**1367>1366**（越界）；`w=1366` → right=1374。高度：`h=725` → y=8、bottom=**733>728**。偏移工作区 `(100,50,1400,800)`、宽 1395 → x=108、right=**1503>1500**（y 未越；`clamp_point` 返回 (108,402)）。窗口尺寸 1359 本身 `<=1366`，并非「大于工作区」。
- 影响：当前是未接入的纯函数边界；若 C2 给面板/主窗传接近工作区宽高的尺寸，clamp 后仍会越出工作区，违背 docstring「把窗口左上角夹到工作区内」与 C2「wholly in work」。
- 建议：区分 `w <= ww` 与 `w > ww`：当 `w <= ww` 时，收缩该轴有效留白到可用范围（如 `eff_m = min(m, max(0, (ww - w)//2))`，或最简 `x = max(l, min(x, l + ww - w))`），保证 `l <= x` 且 `x+w <= l+ww`；只有 `w > ww` 才保留「贴左上 + margin」的溢出策略并在文档写明。补测 `w=ww-m`、`ww-m+1`、`ww`、`ww+1` 与偏移/负 origin 工作区、高度同理。

### m2 [Minor·建议本轮修] 空值 `--sim-workarea=` 因 truthiness 被当作「未提供」：`--ui-info --sim-workarea=` 静默输出真实环境（`simulated:false`，rc0）；孤立 `--sim-workarea=` 不 exit 2 而落入正常启动

- 位置：`run_ui.py:166`（`if args.sim_workarea:`）、`:174`（`if args.sim_workarea:`）；测试 `tests/test_ui_viewport.py:186-190` 只测非空的 `bad` 与 `1366x728`。
- 探针实测：
  - `python -B run_ui.py --ui-info --sim-workarea=` → **rc 0**，输出 `simulated:false`、真实 work_area `[0,0,2560,1392]`；用户显式给了非法空值，却被静默当成真实诊断。
  - `python -B run_ui.py --sim-workarea=`（孤立）→ 未打印「仅用于 --ui-info」也未 exit 2，而是继续通过镜像检查并启动引擎/窗口（我的探针约 30s 超时终止并刷新 ignored `frame_ui.png`，见文首披露）。
- 影响：与 `--sim-workarea` help「仅与 --ui-info 联用」及 m110/入口「非法值/孤立退出 2」矛盾；脚本把空环境变量传给 `--sim-workarea` 时会误入正常 UI 启动，而预期是得到参数错误。属边界输入，列 Minor，但修复成本极低。
- 建议：两处都改为 `if args.sim_workarea is not None:`（让空串进入 parser 报「格式应为 WxH」→ exit 2）；补两条子进程测试：`--ui-info --sim-workarea=` 与孤立 `--sim-workarea=` 均 rc=2 且不进入启动分支（可在临时目录测试，防再次实际启动）。

### m3 [Minor] 文档把尚不存在的 `--ui-scale` CLI 写成「仅解析未应用/尚未应用」

- 位置：`_analysis/m110_v35_c1_viewport.md:32`、`:43`；`docs/PENTAX-K3II-当前入口-v35.0-2026-12-20.md:64`；`docs/PENTAX-K3II-收口-v35.0-2026-12-20.md:71`。
- 实际：`run_ui.py:113-161` 的 argparse **没有 `--ui-scale`**；`run_ui.py --ui-info --ui-scale 1.25` 报 `unrecognized arguments: --ui-scale 1.25`、exit 2。C1 只有 Python 层 `resolve_ui_scale(spec, dpi_ratio)` 与 `viewport_info(ui_scale=...)` 的解析/诊断字段。
- 影响：读者会以为 CLI flag 已存在、只是未生效；m109 计划的 `--ui-scale {auto|0.75..2.0}` 未交付但文字像部分交付。未在 README 出现，范围有限。
- 建议：改为「C1 未新增 `--ui-scale` CLI；仅准备 `resolve_ui_scale()` 纯函数与 `viewport_info(ui_scale=...)` 的解析/诊断，C2 再加 CLI 并应用到 Tk scaling/尺寸」；或在 C2 真正加 flag 前不要把带 `--` 的名字写成已有功能。

### m4 [Minor] `normalize_work_area` 校验可被 top-level 字符串/映射/非整数绕过；`classify/fit` 的 `chrome`/`margin` 对坏类型抛 TypeError/IndexError 而非 ValueError、负 chrome 被接受

- 位置：`k3ii/ui/viewport.py:41-58`（`tuple(value)` 后只按长度与 `int()`）、`:167`/`:177`（`tuple(chrome)[1]`、`int(margin)`）；测试 `tests/test_ui_viewport.py:68-80` 只测常规元组/列表和明显坏长度。
- 只读探针：`normalize_work_area('1234') == (1,2,3,4)`、`normalize_work_area('88') == (0,0,8,8)`（把字符串字符当坐标）；`{1:2,3:4,5:6,7:8}` 取 dict 键得 `(1,3,5,7)`；`(0,0,100.9,200.9)` 截断为 `(0,0,100,200)`；`(0,0,True,True)` → `(0,0,1,1)`。`classify_viewport(..., chrome=0)` → `TypeError: 'int' object is not iterable`；`chrome=(16,)` → `IndexError`；`chrome=(16,-100)` 被接受并让 `fit_main_size((0,0,1050,1349))` 返回完整 1034×1293（负窗框反而放宽约束）。
- 影响：CLI 路径只走 `parse_sim_workarea`（返回规范四元组），正常调用不触发；但 `work_area_override`/`work_area`/`viewport_info(simulated_workarea=...)` 是公开参数，未来 C2 若从 prefs/配置注入，错误输入可能静默变值。
- 建议：`normalize_work_area` 先拒绝 `str/bytes/bytearray/Mapping`，只接受非字符串序列；坐标元素拒绝 `bool` 与非整数 float（或至少在文档明确会截断/接受数字字符串——现测试 `:77` 依赖数字字符串元素，保留元素级转换但拒绝顶层字符串即可）。抽出 `_chrome_dims(chrome)` 校验 2 元、可 int、非负，非法统一抛 `ValueError`；`margin` 校验有限且非负或明确允许截断。补对应测试。

### m5 [Minor] CLI 测试在含镜像/检查点的仓库内运行，未真正验证「不依赖镜像/检查点/不建窗/不加载 Tk/引擎」；若 `--ui-info` 被挪到镜像检查之后测试仍会过

- 位置：`tests/test_ui_viewport.py:166-195`（`:172` 注释「无需镜像/检查点（在设备启动前返回）」，`:179-185` 跑本机实际 `--ui-info`，`:191-195` 只做源码子串与 `--help` 检查）。
- 问题：测试 cwd=仓库根，`_analysis/p0_image.bin` 与 `_checkpoints/boot.k3s` 都存在；测试没有隔离它们，也没有检查子进程 `sys.modules` 或文件 open。`--ui-info` 分支当前确在 `IMAGE.exists()`（`run_ui.py:182`）之前返回，但这是靠读源码确认，测试本身不防回归。
- 建议：① 用 `tmp_path` 放一份 `run_ui.py` 副本（其 `ROOT` 变为空目录），`PYTHONPATH` 指向仓库跑 `--ui-info`，断言 rc0 且输出 JSON；若放到镜像检查后该测试会失败。② 加一条带 `-c`/`sys.addaudithook` 的小子进程，断言无 `tkinter/PIL/k3ii.ui.app` 导入、无 `p0_image.bin`/`boot.k3s` open；若 M2 选择解耦，再加 `unicorn` 不在 `sys.modules`、无 `k3ii.ui.session`。

### m6 [Minor] 测试写死本机 96DPI（`dpi_ratio==1.0`、`ui_scale_effective==1.0`）与真实 `screen` 值，HiDPI 主机或 C2 启用 DPI 感知后会脆

- 位置：`tests/test_ui_viewport.py:129`（`info['dpi_ratio'] == 1.0`、`ui_scale_effective == 1.0`）、`:130`（等于 `get_screen_size()`，尚可）、`:178`（模拟报告的 `ui_scale_effective == 1.0`，实际来自 `GetDpiForSystem`）；`:114-120` 的 host probe 已用合理范围（0.5–4.0），两者风格不一致。
- 影响：本机 96DPI 通过；但测试层面把「本机 96DPI」当成契约，换 125%/150% 机器、远程桌面或 C2 开启 DPI awareness 后 `GetDpiForSystem` 可能报 120/144，导致测试红而产品未错。
- 建议：host 断言改范围 + 关系式：`0.5 <= dpi <= 4.0`、`ui_scale_effective == resolve_ui_scale('auto', info['dpi_ratio'])`；模拟 1366×728 的 expected effective 同样由 `info['dpi_ratio']` 推导（或在 fake root 用例里固定 120→1.25）；保持 `_Root(120.0)` 的精确断言做 DPI 逻辑验证。

## 3. Nit

- **N1** `_analysis/m110_v35_c1_viewport.md:14` 列常量 `UI_SCALE_RANGE=(0.75,2.0)`，`viewport.py:25-26` 实际为 `UI_SCALE_MIN=0.75`、`UI_SCALE_MAX=2.0`，无 `UI_SCALE_RANGE`。请同步文档或补常量。
- **N2** 回退默认值在输出中不可区分：`viewport.py:6-9,76-95,98-117,241-265` 在非 Windows 或 Win32 失败时回退 `DEFAULT_SCREEN=(2560,1440)`/整屏，但 JSON 只给 `simulated:false`，未给「实测/回退」来源。模块 docstring 已披露回退，但 `--ui-info` 的 JSON 消费者可能把回退默认屏误当实测（`platform: linux` 时尤其）。建议加 `screen_source`/`work_area_source`（win32/fallback）或 `measured` 字段。
- **N3** `viewport.py:71-72` 与 `:113` 对模拟工作区/实际工作区设了 `w>=320,h>=240` 下限；真实工作区小于该阈值时 `get_work_area` 会静默退回整屏（丢任务栏信息），且文档只写「无 API/异常回退」未写阈值；与 `fit_main_size` 测试 `(0,0,20,20)` 可算形成口径差。影响极小，建议文档注明或在 `get_work_area` 只拒 0/负值。
- **N4** `resolve_ui_scale`（`viewport.py:143-159`）对显式值隐式 `round(...,2)` 且未在 docstring 说明：探针 `resolve_ui_scale(1.005,1.0) == 1.0`；NaN 走「超出范围 0.75..2.00」文案（其实不是范围问题）。C2 若接 CLI 建议明确「只接受两位小数或四舍五入」，NaN/inf 用单独文案；非阻塞。
- **N5 [时点 Nit]** `README.md:7` 已写「测试 **657 项**全绿」，但复核时 `_analysis/m110*` 只有报告、无 `m110_gate_v35_c1.txt`，m110 §6、入口/收口/验收的 C1 gate/clean-clone/独立复核仍「待回填」，且 leader 说明全量 gate 正在跑。建议在最终 gate 实跑通过后再保留「全绿」，或先写成「focused 165 passed；全量 gate 运行中」，通过后回填收据（与此前 reviewer-v35-b N4 同类）。

## 4. 已验证通过（未发现问题）

### 4.1 Win32 调用正确性（静态 + 实机只读探针）

- `viewport.py:104-114`：`SystemParametersInfoW(SPI_GETWORKAREA=0x0030, 0, byref(rect), 0)`；`_RECT` 四字段 `ctypes.c_long`（Windows LL/LLP64 下 `LONG` 为 32-bit，与 Win32 `RECT` 一致）；`spi.argtypes=[c_uint,c_uint,c_void_p,c_uint]`、`restype=c_int`（BOOL），`byref` 可作 `c_void_p` 传入；本机探针返回 `(0,0,2560,1392)`，与 Tk 屏幕 2560×1440 任务栏 48px 一致。
- `viewport.py:89-94`：`GetSystemMetrics(0/1)` 未显式设 argtypes/restype，但 ctypes 默认 `c_int` 对 `int GetSystemMetrics(int)` 正确，宽度/高度在 32-bit 范围内无截断风险。
- `viewport.py:130-139`：`GetDpiForSystem` `argtypes=[]`/`restype=c_uint` 正确，缺失/异常被 `except` 捕获回退 1.0；本机 96 → 1.0。
- 只读性：`get_screen_size/get_work_area/get_dpi_ratio` 都只调用查询 API，无 Set/写操作；`work_area_for_root` 仅在真实 Tk root（有 `.tk` 且 `winfo_id` 可调用）时走 Win32，fake root 回退整屏，保持旧测试几何；override 优先。探针与读码均未发现结构体/指针/64 位问题。
- `get_work_area` 拒绝 `ok=0` 或尺寸 `<320×240` 时回退 `(0,0,sw,sh)`；`screen=None` 用 `get_screen_size()`；`screen` 给定时先校验正数。异常安全符合声明（除 N3/N2）。

### 4.2 纯逻辑（除 M1/m1/m4 外）

- `classify_viewport` 高度边界：1050×1349（按现实现）、1050×1348→compact、1049×1349→compact；偏移 origin `(100,50,1050,1349)` 按宽高判 full；`(w,h)` 2 元组归一 `(0,0,w,h)`；零/负尺寸抛 ValueError。
- `fit_main_size`：本机 2560×1392 → (1034,1293) 不放大；1920×1080→(1034,1024)；1366×728→(1034,672)；1280×720→(1034,664)；极小 20×20→(4,1)、10×10→(1,1) 不为 0/负（文档/测试明示最小 1px 由上层 compact 兜底；C2 注意此情形 fit 本身仍大于工作区）。
- `resolve_ui_scale`：`auto/None/''/大小写 AUTO/带空白` 正确；`dpi_ratio` 非法/NaN/inf/≤0 回退 1.0；auto 夹到 0.75/2.0；显式 0.75/1/1.25/1.5/2.0 通过，越界/非数字/NaN/inf 抛 ValueError（N4 舍入文案除外）。
- `parse_sim_workarea`：`1366x728`/` 1280X720 `/`1920×1080` 正确；`bad`/`0x720`/`1366x`/`1366x239`/`320x0`/`1x2x3`/空串/小数/缺项均 ValueError。`normalize_work_area` 对规范 2/4 元组、数字字符串列表、偏移 origin 正确（m4 所列异常输入除外）。
- `clamp_positions`：返回新 dict、未知 id 跳过、列表 sizes 可用、margin 自定义；偏移/负 origin 正常（除 m1 带宽度的临界带）。
- `viewport_info`：字段齐全（schema/platform/screen/work_area/dpi_ratio/ui_scale/ui_scale_effective/design_main/chrome/margin/viewport_class/fit_main/simulated）；模拟只覆盖 work_area、`screen` 保留真实值；fake root 120fpixels→1.25、auto→1.25；非法 `ui_scale='9'` 抛 ValueError。

### 4.3 `--ui-info` 接线/错误码/帮助（M2/m2 以外）

- 正常非空参数下在 `IMAGE.exists()` 检查（`run_ui.py:182`）、TkApp/InputBridge/make_default_source 导入（`:187-190`）、`EmulatorSession().start()`（`:193`）、`CHECKPOINT.exists()`（`:192`）之前返回；未建窗、未实例化会话/引擎、未读镜像/检查点/写文件（audit hook 无非代码 open，`OPENED []`）；仅只读 Win32。
- 本机 `--ui-info` 输出与 m110 一致：screen [2560,1440]、work_area [0,0,2560,1392]、dpi_ratio 1.0、ui_scale_effective 1.0、full、fit [1034,1293]、simulated false；`--sim-workarea 1366x728` → compact、fit [1034,672]、simulated true、screen 仍真实。
- 非空非法模拟（`1366x239`/`bad`/空白）→ stdout「参数错误：…」exit 2；非空孤立 `--sim-workarea 1366x728` →「仅用于 --ui-info」exit 2；`--help` exit 0 且列出两项；正常 exit 0、输出纯 JSON 可解析。空串例外见 m2。
- 帮助/docstring：`run_ui.py:19` docstring 示例、`:156-159` help、README `:365`、入口 §5、收口 §7、验收 Phase C1、推进时间线均已同步（除 m3/ N5/M1 数字/M2 口径/N1）。

### 4.4 文档诚实边界（总体）

- 明确写「C1 纯逻辑/只读诊断，未改变真实窗口大小/布局/像素，C2 才接入 fit/compact/面板 work-area/--ui-scale」；明确「`--sim-workarea` 是显式模拟，不等价真实 125%/150% DPI 屏」「未做真实 DPI 屏验证」「未发布、未改固件/镜像/检查点/引擎/旧屏像素」；README/入口/收口/验收/推进口径一致，未发现把 C1 说成已实现响应式布局或真实 HiDPI 验证。
- `--ui-info` 的正常路径未触碰固件/镜像/检查点、不建窗为真；仅 m110:25 的导入链表述与 m3 的 `--ui-scale` 措辞过度（已列 M2/m3）；其他「不 import Tk/PIL/unicorn/固件」均限定于 `viewport.py` 文件，静态为真。

## 5. C2 注意点（基于本轮发现）

1. **先修 M1/m1，再接入真实布局**：统一 `client`/`outer` 两套尺寸；`fit_main_size` 目前返回客户区，`clamp_point` 的 w/h 按整窗处理，建议提供 `outer_size = fit_main + chrome` 或直接提供接受 chrome 的 fit/clamp API；实测 chrome（README 1036×1325 vs 1034×1293 → 2×32）与估算 (16,40) 不同，C2 最好动态取 `winfo_rootx()-winfo_x()`、`winfo_rooty()-winfo_y()`（注意 Tk 边框/标题栏口径）并写进测试。
2. **auto DPI 与 Tk scaling 顺序**：`get_dpi_ratio(root)` 用的是 `winfo_fpixels('1i')`；若 C2 先设置 `tk scaling` 再调用，auto 可能读到已放大的缩放而自乘。应在应用 `--ui-scale` 前取 DPI，或 OS API 与 Tk scaling 分开，并固定测试 fake root。
3. **极小工作区/面板**：`fit_main_size` 在 h<chrome+2m 时最小 1px 仍超工作区（如 20×20→(4,1)），`clamp_point` 对大于工作区的窗口只贴左上不保证内收；C2 的 compact 策略（滚动/折叠/min 尺寸）需显式定义这些退化情况。m109 估算三面板一列高 1416–1426 > 1384 可用高，仍须多列/安全回退，不能只换变量。
4. **工作区范围**：`work_area_for_root` 只查主屏 Win32 `SPI_GETWORKAREA`；偏移工作区测试目前仅正 left/top，多显示器/负坐标/任务栏在左上的情况未覆盖；若 C2 涉及副屏或窗口迁移，要明确仍只支持主屏还是扩展 monitor 参数。
5. **模拟与真实分离**：`--sim-workarea` 只用于诊断/测试，C2 若为截图/烟测临时改变真实窗口几何，必须在输出/截图/文档显式标 `simulated`，且不要把它伪装成真实 DPI 验证；`--ui-info` 若用于 C4 便携包预检，先按 M2 解耦导入或修正预期（缺 unicorn 时应能诊断而不是 ImportError）。
6. **测试**：按 m5 做缺资产隔离与运行时导入断言；按 m6 去主机 DPI 硬编码；按 m1/M1 补边界表（1066×1349、clamp 临界带、空 `--sim-workarea=`）。
7. **收尾**：等最终 gate/clean-clone 实跑后回填 m110 §6、入口/收口/验收/README（当前待填；README 已先写「全绿」，注意 N5 时点）。

## 6. 局限

- 未运行 pytest/Tk/全量 gate/clean-clone（按 lead 要求）；`collect 657`、`20 focused 165 passed`、`10.25s` 等实跑结果未独立复跑，仅静态复核 `def test_`=643、新文件 9、19 个既有 focused 文件静态和 156（+9=165）与提交说明一致。
- 未做真实 125%/150% DPI 屏测试（本机仅 96DPI 2560×1440），与作者声明一致；也未在无 unicorn 的环境实测 `--ui-info` 失败，M2 由导入链静态与探针 `sys.modules` 推得。
- 探针为只读/进程内小脚本，无临时文件落盘；唯一副作用是文首披露的空 `--sim-workarea=` 误启动刷新 ignored `_analysis/frame_ui.png`，未改任何 tracked 文件；本报告是唯一写入的仓库文件（`_analysis/m110_review_v35_c1.md`）。

---

# 7. Addendum（第二轮只读复核 · 修复提交 `b28ad24` 相对 `d8cf23c`）

- 复核时点：`HEAD b28ad24`，父 `d8cf23c`（diff 11 文件 +533/−161，含本报告入库、`k3ii/ui/__init__.py`、`viewport.py`、`run_ui.py`、`tests/test_ui_viewport.py`、README、m110、4 份 v35 docs）。方式：只读 diff/源码 + 只读小探针（`-B`、纯函数 + 仅 `--ui-info` 子进程/进程内 audit hook；**未跑 pytest/Tk/全量 gate，未再运行任何非 `--ui-info` 的 run_ui，无新增副作用/文件**）。工作树唯一 untracked 仍为并发 C2 的 `k3ii/ui/panel_layout.py`（非本提交）。
- **结论：M1、M2 均闭环；m1–m6 全部闭环；N1/N2 闭环；未发现新的 Blocker/Major，未发现修复引入的功能回归。** 仅余 2 条文档/校验边界 Nit（N6/N7）与既有时点项（最终 gate/clean-clone 收据待回填）。

## 7.1 逐项闭环确认

| 上轮 finding | `b28ad24` 修复与复核证据 | 结论 |
|---|---|---|
| **Major M1** chrome 宽 16 未计入 | `viewport.py:223-241` 经 `_chrome_dims` 取 `(cw,ch)`：`full=(dw+cw+2m<=w) and (dh+ch+2m<=h)`、`max_w=max(1,w-cw-2m)`。探针：`classify 1066×1349=full`、`1065×1349=compact`、`1066×1348=compact`；`fit(1050×1349)=(1018,1293)`、`1024×768=(992,712)`、`800×600=(768,544)`、`320×240=(288,184)`、`20×20=(1,1)`。tests:21-61 锁边界/自定义 chrome/margin/非法 ValueError；m110/入口/验收改为 1066×1349、992/768。 | **闭环** |
| **Major M2** `--ui-info` 包初始化加载 unicorn/EmulatorSession | `k3ii/ui/__init__.py:10-57` 改 PEP 562 惰性导出（`importlib.import_module`+`__getattr__` 缓存+`__dir__`）。审计探针 `run_ui.main(['--ui-info','--sim-workarea','1366x728'])`：`unicorn/tkinter/PIL/k3ii.engine/k3ii.ui.session/k3ii.ui.input/k3ii.ui.app` 全 **False**，仅 `k3ii.ui.viewport=True`；非代码文件 open 为空；随后 `from k3ii.ui import EmulatorSession, SessionError` 正常且 `unicorn` 仍未加载。tests:207-224（隔离进程导入断言）、tests:226-290（复制 run_ui 到无 `_analysis/_checkpoints` 临时目录 rc0 + sys.modules/audit hook + 空/非法/孤立 rc2）已把证明变成运行时测试；文档口吻同步为「未导入 TkApp、未实例化/启动 EmulatorSession、不启动引擎、不读镜像/检查点；诊断链不加载 unicorn/Tk/PIL/session」。 | **闭环** |
| **Minor m1** clamp 留白临界越界 | `viewport.py:244-263`：`w<=ww` 时 `em=min(m,max(0,(ww-w)//2))` 收缩留白并夹取，仅 `w>ww` 贴 `l/t` 并保留溢出。探针：`(-100,-100,1359,700,1366×728)=(3,8)`（右缘 1362≤1366）、`1366×728→(0,0)`、`1367×729→(0,0)`；偏移 `(100,50,1400,800)/1395×800→(102,50)`（右缘 1497≤1500）。tests:98-128 覆盖临界/超大/偏移；超大 fallback 由 `l+m` 改 `l/t` 已同步 m110/docstring/测试。 | **闭环** |
| **Minor m2** 空 `--sim-workarea=` | `run_ui.py:166,174` 改 `is not None`；探针 `--ui-info --sim-workarea=` rc2「参数错误…''」，孤立 `--sim-workarea=` rc2「仅用于 --ui-info…」；tests:253-259 覆盖并断言文案。 | **闭环** |
| **Minor m3** `--ui-scale` CLI 措辞 | m110:29、入口:65、收口:72、验收:35 均明写「C1 没有 `--ui-scale` CLI；仅 API/诊断字段，C2 再新增并应用」；代码无该 flag，与文档一致。 | **闭环** |
| **Minor m4** 输入校验 | `viewport.py:30-86,89-108` 新增 `_integer/_as_int_pair/_chrome_dims/_margin` 并用于 classify/fit/clamp。探针拒绝 `'1234'/dict/bool/非整 float/1e2/NaN/Inf`，`chrome=0/(16,)/(16,-1)/(16,1.5)`、`margin=True/-1` 均 ValueError；tests:38-43,79-95 覆盖；规范 `[0,0,'1280','720']`、`(0,0,100.0,200.0)` 仍接受。 | **基本闭环**（残余 Nit N7） |
| **Minor m5** 资产/导入隔离未测 | tests:207-290 增加无资产临时目录副本运行、子进程 `sys.modules`+audit hook open 断言；CLI 正常/空/非法/孤立/help 全覆盖。 | **闭环** |
| **Minor m6** 写死 96DPI | tests:159-173,243,252 改 `0.5<=dpi<=4.0` + `ui_scale_effective == resolve_ui_scale('auto', dpi_ratio)`；fake root 120→1.25 精确断言保留。 | **闭环** |
| **Nit N1** `UI_SCALE_RANGE` 不存在 | m110:15 改列 `UI_SCALE_DEFAULT='auto'`、`UI_SCALE_MIN=0.75`、`UI_SCALE_MAX=2.0`（明注无 UI_SCALE_RANGE）。 | **闭环** |
| **Nit N2** 回退来源不可区分 | `viewport.py:135-178,298-346` 增 `_probe_screen_size/_probe_work_area` 与 `screen_source/work_area_source`（win32/fallback/root/root_override/screen_fallback/simulated）；探针本机 `win32/win32`、模拟 `win32/simulated`；tests:152-190 覆盖 fake root/override。 | **闭环** |
| **Nit N4** 舍入/NaN 文案 | NaN/inf 报错改「超出范围 …（含非有限数）」，`round(v,2)` 保留并由 tests:73 锁定。 | **行为闭环；文档残留 N6** |
| **Nit N5 / 时点** | m110、入口、收口、验收的修订后提交/gate/clean-clone 仍「待填」；复核时 `_analysis/m110_gate_c1_final.txt` 尚不存在，README 已写「658 项全绿」。 | **待最终 gate 实跑后回填**（时点项，不计新缺陷） |

## 7.2 残留 / 新发现（均 Nit，不阻塞）

- **N6（新 Nit，注释/文档不一致）**：`k3ii/ui/viewport.py:205` 的 `resolve_ui_scale` docstring 仍是「显式数字需在范围内（非法抛 ValueError）」，**没有**写明显式值会 `round(v,2)`；而 `tests/test_ui_viewport.py:73` 写「显式值 round 到 2 位（docstring 明示）」、`_analysis/m110_v35_c1_viewport.md:19` 写「`round(v,2)`（docstring 明示）」——docstring 实际未明示。建议补一句「显式值四舍五入保留 2 位（如 1.005→1.0）」或删「docstring 明示」措辞。纯文案。
- **N7（新 Nit，校验边界）**：`_as_int_pair`/`normalize_work_area` 仅 `isinstance(value, dict)` 排除映射；非 dict 的 `collections.abc.Mapping`（如 `MappingProxyType`）或顶层 set 仍可迭代进 `tuple()`；`parse_sim_workarea` 仍用裸 `int()`（未走 `_integer`，会接受下划线数字字面量如 `1_366x728`）。正常 CLI/API 不触发，建议统一拒绝 `Mapping/Set`、parse 用 `_integer`（保留 320×240 下限与空格/×/X 兼容）即可。
- **说明（非缺陷）**：clamp 超大窗口 fallback 改为 `(l,t)` 是行为变更，但 m110/docstring/测试/入口均已同步为「仅超大贴左/上并保留溢出」，未发现调用方依赖旧 `(l+m,t+m)`；C2 按新契约接入即可。

## 7.3 复核局限

- 未运行 pytest/Tk/全量 gate/clean-clone；`tests/test_ui_viewport.py` 静态为 **10 个 test 函数**，collect 658/源 def 644/20 focused 166 与提交说明一致但未实跑/未复算全仓总数；最终收据待主代理回填。
- 仅只读纯函数探针与 `--ui-info`（含非代码文件 open 审计），无脚本/临时文件落盘；除追加本 addendum 到 `_analysis/m110_review_v35_c1.md` 外未修改任何文件。
