# PENTAX K-3 II 固件模拟器 · 自主长程计划 v23.0（2026-12-19 凌晨场 · 虚拟双拨轮 + 可调参数扩容）

> 触发：用户 2026-12-19 01:33 本机反馈：**「增加独立的虚拟前/后拨轮控件需要更多可调参数，参考GFX项目的完成程度，进行长程任务规划」**。
> 基线：v22.0 收口 HEAD **8abbe25**（代码/测试 86babac）；**541 tests**；工作树 clean；python 0；`--fast` 33.9 s（v22 clean-clone）。
> 新 goal：**`goal-1618a6f4-6c72-4dc7-bd33-dab45bc43398`**（创建 v23.0；02:23 用户新指令后 edit objective 为 v23 收口 + v24+ 窗口显示至 11:30 → rev2 → resume → rev3 armed）。
> 上一轮：[收口 v22.0](PENTAX-K3II-收口-v22.0-2026-12-18.md) · [当前入口 v22.0](PENTAX-K3II-当前入口-v22.0-2026-12-18.md) · [计划 v22.0](PENTAX-K3II-自主长程计划-v22.0-2026-12-18.md)。
> 状态：**v23.0 已执行并收口（2026-12-19 02:43，含复核修复后终检）**；随后进入 [v24.0 窗口显示计划](PENTAX-K3II-自主长程计划-v24.0-2026-12-19.md)（02:25→11:30）。执行结果见 §9 与 [收口 v23.0](PENTAX-K3II-收口-v23.0-2026-12-19.md)。

**一句话**：v22 只给了 4 个曝光参数和 `−/+` 表格；本轮把宿主参数扩到 **16 个**，并把 **独立的前/后虚拟拨轮** 做成一等控件——各自可选目标、各自读数、滚轮/横向拖动旋转/轮心重置；按 K-3 II 手册 A4『E-Dial Programming』的证据做「前/后拨轮按曝光模式默认」的宿主演示；GFX 只借控件交互与信息架构，不借重资产。

---

## 0. 一页纸

| 问题 | 答案 |
|---|---|
| 现在在哪（01:40 实测） | HEAD `8abbe25`；worktree clean；python 0；**541 tests collected**（源 def 527）；v22 收口完成；窗口有 11 键 + 常驻按键说明 + 4 参数 `−/+` 台（未选中没有拨轮控件） |
| 用户要什么 | ① **独立的虚拟前 / 后拨轮控件**（不是只有一个参数表）；② **更多可调参数**（只有 4 个时拨轮没有可指派的目标）；③ **参考 GFX 的完成程度**；④ 做**长程任务规划** |
| 本轮范围 | v23.0：m78 普查/计划 → m79 参数目录 16 项 → m80 双拨轮（pure + Tk）→ m81 分组参数台/帮助/文案 → m82 曝光模式×E-Dial 默认绑定（拉伸）→ m83 验证/复核/收口（详见 §4） |
| 怎么算完成 | §5 的 DoD 全部满足或如实记未完成：默认渲染逐字节不变；新参数有可验证的屏幕影响；双拨轮可独立操作；测试/全量 gate/verify/doc audit/consistency 过；真实窗口 CUA 截图 + 真输入 hash；独立复核；收口文档 + 提交 + 树 clean |
| 怎么防跑偏 | 每项判据可证伪；先 P0（参数→拨轮→接线）再拉伸（模式绑定）；**宿主演示** 边界写在代码/界面/文档；不改引擎/镜像/检查点/基线；不重开已结案逆向；到点不好看就如实写未完成 |
| 什么时候停 | 全部 DoD 满足，或用户叫停。中途「时间不够」不是完成：把没做的记进收口 §未做并明确未完成项 |

---

## 1. 用户到底点了什么

v22.0 已经：
- 窗口里加了常驻 `按键说明`（当前页上下文 + 11 键图例 + 不可点提示）；
- 加了 `参数调节（宿主演示）`：**快门速度 / 光圈 / ISO / 曝光补偿** 4 项，每项 `−` 数值 `+` 或滚轮；只重画 Status / Live View / Info selection 的示意值。

用户 01:33 的反馈点出三个缺口：
1. **没有『独立的虚拟前/后拨轮控件』**：屏幕上只有手册图元里的弧线/拨盘（装饰、不可点），窗口里没有两个像拨轮一样的控件；
2. **可调参数只有 4 个**：拨轮若只能调 4 项，谈不上「前/后各有目标」「E-Dial 编程」；
3. **参考 GFX 的完成程度**：不是照抄，而是看 GFX 把控件做到什么程度（拨轮可转可点、模式/对焦/白平衡等设置广、输入可绑定、有说明有反馈），据此定我们这条路线（**宿主演示、诚实标注**）的长程顺序。

---

## 2. 参考 GFX100S：完成程度普查（2026-12-19 本机快照）

> 对象：`F:/gfx100s-emulator/gfx100s-emulator-main`（Kotlin/JavaFX 源码快照）。**只读**；详表/命令见 `_analysis/m78_gfx_controls_census.md`（子代理 `gfx-census`）。

### 2.1 量级（实测）

| 维度 | GFX100S（本机快照 v0.3.0） | K-3 II（v22.0 本项目） |
|---|---|---|
| 源码规模 | **969 个 `.kt` / 16,397,737 B / 312,891 行**（main 490 / test 479；desktop main 90 / 37,559 行） | 以 `git ls-files` 计数为准；测试 541 collected（v23 后 552） |
| 测试 | desktop/src/test **123 个 `.kt` + 1 个 `.java`**；静态 `@Test` **534** 处（不是通过数） | 16 个 `tests/test_*.py`（v22 后 541 collected；v23 后 552） |
| 组件目录 | **49**（`components/*` 顶层；v0.3.0） | 单包设备类（早期 9 个） |
| 交付形态 | 六面机身工作台 + 完整固件运行（JavaFX / Dynarmic / Vulkan） | Tk 窗口：宿主手册示意屏（路线 A）+ 按键 + 参数台；固件 UI 服务未调度（已结案逆向边界） |

### 2.2 控件/输入完成度（GFX 值得对照的部分）

| 项 | GFX 实测事实（出处） | v22 K-3 II |
|---|---|---|
| 前/后命令拨轮 | 前/后 Command Dial：hover **滚轮** 或 **横向拖动** 逐格（源码 6 px 起拖、14 px/detent）、**点中心**发 `frontDialPress`/`rearDialPress`；`Controls` 有 `COMMAND DIALS` 条（`docs/manual/USER_MANUAL.md` §3；`CameraStudio.kt`） | 机壳有 `front.e_dial` / `top.rear_dial` 图元但不可操作；v22 无拨轮控件 → v23 做独立前/后虚拟拨轮（宿主演示） |
| 拨轮落到固件 | front：`soc-gpio.frontDialDetents`（2-pin 正交，GPIO(1,2)/(1,3)）；rear：`soc-adc.rearDialDetents`（CH7/CH11 Gray）；`frontDialPress`/`rearDialPress` 是 buttons 位；HTTP `/api/adc` 的相对步进只是 `ControlServer` 别名（`GpioFactory.kt`/`AdcFactory.kt`/`ControlServer.kt`） | **不能**：C-Core 采样/固件消费不可达；本项目的拨轮只能是**宿主演示**，不能声称为固件输入 |
| 模式转盘 | `ShootingControlsState.MODE_DIAL_SLOTS` 10 槽（P/S/A/M/C1–C6）；可滚轮/旋转拖动（22° 源码阈值）/右键直跳/`Controls` 选择 | 无；仅顶视图 `top.mode_dial` 装饰弧线（`_dial_ticks` 纯装饰） |
| 对焦/拍摄形态 | `FOCUS_MODES` 3（AF-S/AF-C/MF）；STILL/MOVIE 两态；两段快门 S1/S2；`ShootingControlsPane` summary badge（`STILL · P · AF-S`） | 11 键条（含 S1/S2/AF 等）；无对焦形态/拍摄形态控件 |
| 输入绑定 | `CameraInputAction` **36** 项 STEP/HOLD（文档 `USER_MANUAL.md:142` 写 35，差 1；以枚举 36 为准）；`GamepadInput` 26、默认映射 21 动作/25 输入、4 槽手柄；键盘 chord 可绑定（默认空） | 11 键固定；无自定义快捷键/手柄；v23 拨轮有滚轮/拖动/轮心/±/目标◀▶ |
| 说明/反馈 | `Controls` 对话框、tooltip、状态徽标/状态信息、可改绑定 | v22 常驻 `按键说明` + 状态栏；v23 加拨轮目标/读数/角度指针 + 状态栏反馈 + 帮助里的操作说明 |

### 2.3 可调参数的广度（GFX 的『完成程度』不只是拨轮）

GFX 把可调面铺到：曝光/模式（P/S/A/M/C1–C6）、AF-S/C/MF、胶片模拟/白平衡、镜头（12 支）、12 槽滤镜、**6 个 3D 场景 preset**（README 写 5，源码有 6）、IBIS、SD/音频、4 套机身主题 / 5 套 UI 主题 / 6 语言、HTTP API（`127.0.0.1:8787`；OpenAPI 3.1.0，27 paths / 39 operations）等。**我们的取舍**：
- **借**：① 拨轮是独立控件，且**滚动/横向拖动/点中心/按钮**都能驱动；② 拨轮的目标/功能可指派；③ 参数面要广（至少覆盖状态屏/实时取景/Live View 上可读的字段）；④ 状态反馈与帮助要常驻；⑤ 「按模式改变拨轮含义」的 E-Dial Programming 思路。
- **不借**：六面机身美术/主题、镜头库/Vulkan 光学、音频、Web/HTTP API、多语言等重资产（规模差一个数量级，单机型目标不匹配）。
- **诚实边界**：GFX 的拨轮最终进入固件；K-3 II 的固件 UI 服务/按键消费不可达（已结案），所以本轮全部是**宿主演示**：只重画本窗口的 PIL 示意值。**不冒充固件/机内状态，不写检查点/镜像/引擎。**

---

## 3. K-3 II 手册证据（本轮功能的事实底座）

> 本机 `_analysis/refs/k-3-2.txt`（`k-3-2.pdf` 的 OCR/文字层）。页码按项目约定双标：**印刷页 / PDF 页**（PDF = 印刷 + 2）。

| 证据 | 手册位置 | 本轮用途 |
|---|---|---|
| 曝光模式：P、Sv（Sensitivity Priority）、Tv、Av、TAv、M、B、X 等；**`Q`/`R` 在状态屏上标出可改的数值**；Tv→Q 改快门、Av→R 改光圈、Sv→R 改 ISO（§「Taking Still Pictures」） | 印刷 p.38–39 / PDF p.40–41；txt 3400–3540 | `exposure_mode` 参数；前/后拨轮的默认目标表；状态屏的 e-dial 提示 |
| **A4 菜单 `E-Dial Programming`**：可为每个曝光模式设 `Q`（前拨轮）/ `R`（后拨轮）/ `M`（绿键）的操作。可选功能：Change Shutter Speed `I`、Change Aperture Value `J`、Change Sensitivity `ISO`、EV Compensation `e`、Return to G Mode `XG`、Program Shift `GSHIFT`、Program Line `GLINE`、`--` 不可用。**默认表**按模式给出（如 Tv: Q=快门；Av: R=光圈；TAv/M: Q=快门、R=光圈、M=GLINE；Sv: R=ISO；等） | 印刷 p.78 / PDF p.80；txt 6667–6720；默认表 p.24 / txt 2142–2170 | **M82 拉伸**：曝光模式切换时套用前/后目标的默认；`套用本模式默认`；`绿键` 仅作说明不伪造（或仅做重置当前拨轮值，明确宿主） |
| EV 补偿：按 EV 补偿键（`J`）然后转后拨轮（`R`），−5…+5 EV；按 `M`（Green 键）复位 | 印刷 p.39–40；txt 3544–3600 | `ev` 的支持依据；绿键=重置的说明 |
| 白平衡选项（AWB/MAWB/Daylight/Shade/Cloudy/荧光灯 4 种/Tungsten/Flash/CTE/手动 1–3/色温 1–3）+ WB 微调（G-M / B-A） | 印刷 p.54–55；txt 4778–4885 | `wb`、`wb_fine` 参数；16 项目录 |
| Custom Image：Bright（默认）、Natural、Portrait、Landscape、Vibrant、Radiant、Muted、Bleach Bypass、Reversal Film、Monochrome、Cross Processing | 印刷 p.56；txt 4962–4975 | `custom_image` 参数 |
| Drive Mode（Single / 连续 H·M·L / 自拍 / 遥控 / 曝光包围 / 反光板锁定 / 多重曝光 / Interval 等） | 印刷 p.48–49；txt 4297–4350 | `drive_mode` 参数 |
| Flash Mode（Auto / Auto+红眼 / Flash On / On+红眼 / 慢速同步 / 慢速+红眼） | 印刷 p.43；txt 3902–3955 | `flash_mode` 参数 |
| 图像格式 / 记录像素 / 质量：File Format `JPEG/RAW/RAW+`；JPEG 像素 24M/14M/6M/2M；JPEG Quality Best/Better/Good；RAW PEF/DNG | 印刷 p.37 与 p.99「Recorded Pixels / Quality Level」；txt 3377–3392, 8299–8306 | `format`、`jpeg_pixels`、`jpeg_quality` 参数 |
| 测光：Multi-segment / Center-weighted / Spot（手册示例 SPOT）；对焦方式 AF.S / AF.C / MF（示例 AF.S） | 印刷 p.42 / p.44；txt 3837–3854, 3981–4020 | `metering`、`focus` 参数 |

> 以上选项是我们从手册文字层直接抄的**菜单值名**；屏幕只画短值/缩写（如 `AF.S`、`SPOT`、`24M`、`BEST`）。数值仍是**手册示例**，不是读机。

---

## 4. v23.0 范围：里程碑与判据

### 4.0 全局边界（先说死）
- **宿主演示**：所有 16 参数与两只拨轮都只改本窗口 PIL 重绘的示意值；不是固件/机内状态，不写入检查点/镜像/引擎，不触发任何真实机内设置变化。
- 不重开已结案逆向；不改镜像/checkpoint/基线；不改引擎；不跑新的逆向探索。
- **默认渲染逐字节不变**：未调整时 `render_status()`, `render_liveview()`, `render_info_select()`, `render_panel*`, `render_pb_*` 与 v22 同 hash；只把默认值透传成同样的字节。
- 用户没说的不做：六面机身、镜头/光学、多语言、HTTP API、音频。v23 不碰。
- 不把「参考 GFX」写成「达到 GFX」：仅控件交互模式/参数广度/反馈的对齐；量级差一个数量级。

### M78 — 基准 + GFX 完成度普查 + 计划（本轮先做）
- 产出：本文件；`_analysis/m78_gfx_controls_census.md`（子代理只读普查，含 §2 数字出处）。
- 记录：起点 Get-Date/HEAD/clean/collect 541/`--fast`；新 goal id。
- DoD：两个文件存在；数字可复核；goal active；不改代码。**提交后**这里写 commit。

### M79 — 参数目录 v2：4 → 16 项（`k3ii/ui/hostparams.py`）
**16 项（5 组；默认值取各屏手册示例 / 手册默认）**：

| 组 | key | 标签 | 值（默认以 **粗体**） | 屏上落点 |
|---|---|---|---|---|
| 曝光 | `exposure_mode` | 曝光模式 | P / Sv / Tv / Av / TAv / M / B / X（**P**） | Status 左上 `P`、LV 左上 `exposure_mode`（长约 3 字符→缩字号）；Info selection 底层 |
| 曝光 | `shutter` | 快门速度 | 1/8000…1″ 14 档（默认 **1/4000**） | Status 快门值、LV 快门（默认 1/2000 仍 LV 示例）、Info |
| 曝光 | `aperture` | 光圈 | F 2.8…F 22 7 档（**F 5.6**） | Status `F 5.6`、LV `F2.8`/`F5.6`、Info |
| 曝光 | `iso` | ISO | 100…25600 9 档（**12800**） | Status/LV/Info |
| 曝光 | `ev` | 曝光补偿 | −3.0…+3.0 13 档（**+1.0**） | Status `+1.0`、LV `+1.0EV`、Info |
| 测光/对焦 | `metering` | 测光方式 | MULTI / CENTER / SPOT（**SPOT**） | Status `SPOT` 文本 |
| 测光/对焦 | `focus` | 对焦方式 | AF.S / AF.C / MF（**AF.S**） | Status 中左文本 |
| 色彩/效果 | `wb` | 白平衡 | AWB, MAWB, DAYLIGHT, SHADE, CLOUDY, FL-DAY, FL-WHITE, FL-COOL, FL-WARM, TUNGSTEN, FLASH, CTE, MWB1, MWB2, MWB3, CT1, CT2, CT3（**AWB**） | Status `AWB`、LV 顶部 `wb` |
| 色彩/效果 | `wb_fine` | 白平衡微调 | WB ±0 / WB G1 A1 / G2 A2 / G3 A3 / M1 B1 / M2 B2 / M3 B3（**WB G1 A1**） | Status 右下 `wb_fine` 文本 |
| 色彩/效果 | `custom_image` | 自定义影像 | BRIGHT, NATURAL, PORTRAIT, LANDSCAPE, VIBRANT, RADIANT, MUTED, BLEACH, REVERSAL, MONO, CROSS（**BRIGHT**） | Status 底部 host 注记（见下） |
| 色彩/效果 | `filter` | 数字滤镜/HDR | HDR AUTO, HDR 1, HDR 2, HDR 3, OFF（**HDR AUTO**） | LV 顶 `filter` 文本；Status host 注记 |
| 画质 | `format` | 文件格式 | RAW / JPEG / RAW+（**RAW**） | LV 底 `format` 文本；Status host 注记 |
| 画质 | `jpeg_pixels` | JPEG 像素 | 24M / 14M / 6M / 2M（**24M**） | Status host 注记 |
| 画质 | `jpeg_quality` | JPEG 品质 | BEST / BETTER / GOOD（**BEST**） | Status host 注记 |
| 驱动/闪光 | `drive_mode` | 驱动模式 | SINGLE, CONT-H, CONT-M, CONT-L, TIMER12, TIMER2, REMOTE, BRACKET, MLU, MULTI, INTERVAL（**SINGLE**） | Status host 注记 |
| 驱动/闪光 | `flash_mode` | 闪光模式 | AUTO, AUTO-R, ON, ON-R, SLOW, SLOW-R（**AUTO**） | Status host 注记 |

**API/行为**：
- `PARAM_ORDER`（16）· `PARAM_GROUPS`（5 组：key 元组 + 中文组名）· `PARAM_SPECS`（label/values/default/group）· `HostParams`：`value/index/step/step_to/reset/reset_key/is_changed/changed_keys/status_values/liveview_overrides/rows/group_rows`。
- `status_values()` 16 键；`liveview_overrides()` 仅『已改过且 LV 有字段』的键（`shutter`,`aperture`,`iso`,`ev`,`exposure_mode`,`wb`,`filter`,`format`）+ 既有格式换算（光圈去空格、EV 补 `EV`）；未改任何 → `{}`。
- `render_status(...)`：`exposure_mode`、`metering`、`focus`、`wb`、`wb_fine` 等直接读 `values`；新「无独立文本字段」的 7 项（custom_image/filter/format/drive_mode/flash_mode/jpeg_pixels/jpeg_quality）在 **至少一项 changed** 时于屏幕底部追加一行小字 `host demo · CUSTOM BRIGHT · DRIVE SINGLE · …`（只显示已改的）。未改默认 → 不画 → 默认字节不变。
- `render_liveview(...)`：`exposure_mode`/`wb`/`filter`/`format` 可直接读 `values`；长模式名缩字号防与 flash 图标重叠；未改 → 默认字节不变。
- `RealStatusSource`：`host_params` 仍是 `HostParams`；`host_param_rows()` 保持返回 16 行（加 `group` 字段）；`adjust_host_param`/`reset_host_params` 兼容；新 `reset_host_param(key)`；`info.host_params` 16 键 + `host_param_overrides`。
- 保留兼容：v22 的 `status_values()` 4 键子集改成 16 键（受影响旧测试按新契约更新）；`STANDBY_EXAMPLE` 增默认键；`LIVEVIEW_EXAMPLE` 一字节不改。
- **测试**：更新 `tests/test_ui_hostparams.py`（v22 契约→v23），新增 16 项默认/步进/clamp/组/每项图标文字、默认 4 屏 hash、改值后可见与 LV 覆盖、info 等。
- DoD：16 项全部 `HostParams` 可 step；默认 hash 与 v22 相同（status `efca484d9370` 等，正常字体）；逐项 changed 后有可见文字/pixel 变化；测试绿；`--fast` 过；报告 `_analysis/m79_hostparams_v2.md`；提交。

### M80 — 独立虚拟前/后拨轮（`k3ii/ui/hostdials.py` + Tk）
**纯逻辑（新模块，无 import、可 AST 审计）**：
- `DIAL_ORDER=('front','rear')`；`DIAL_LABELS={'front':'前拨轮','rear':'后拨轮'}`；`DIAL_DEFAULTS={'front':'shutter','rear':'aperture'}`。
- `HostDials(params)`：`target(dial)`、`assign(dial,key)`、`cycle_target(dial,step)`（循环 16 个 `PARAM_ORDER`；返回新 target）、`turn(dial,delta)`（调 target 对应 param；返回 changed）、`reset_target(dial)`、`reset_value(dial)`、`rows()`（dial/label/target/target_label/value/changed/index/count/angle），`angle(index,count)` 为 0..1 指针位置（**纯函数**，端点/中点可测）。
- 目标变更不改屏幕；只有在 turn 时 `HostParams` 变 → changed。
**Tk 控件（`app.py`）**：
- `_build_dials`：`虚拟前/后拨轮（宿主演示）` LabelFrame，两列；每列 `tk.Canvas` 约 104×104 画：圆盘底、环刻度、指针（随 value index 旋转；改目标时按新参数 index 重算）、中心 `前/后` 字样；右侧 `目标 ◀ 快门速度 ▶`（`◀`/`▶` 按钮循环 target）、`值 1/4000`、`滚轮 / 横向拖动 · 点轮心=重置所控参数`。
- 交互：`<MouseWheel>` 在轮盘/值上 → `turn(dial, ±1)`；`<ButtonPress-1>/<B1-Motion>/<ButtonRelease-1>` 横向拖动（阈值每 ~14 px 一格；松手总位移 <4 px → 轮心点击 = 重置该参数为手册示例）；也可点 `−`/`+` 小按钮（可选）；不要求精准拖到角度。
- 独立：前/后各自 target、各自的 turn；操作前拨轮绝不改后拨轮 target；改 target 后下一次 turn 作用于新 target；再点回原 target 原值仍在。
- 同步：`_refresh_dial_labels()` 与 `_refresh_param_labels()` 在每次 `_step_param`/`_on_dial_turn`/`_on_dial_target`/`_reset_host_params` 后都刷新；`_on_capture` 也刷新；`_step_param` 旧路径（参数表 ±）仍工作且同步拨轮读数。
- 状态栏：`宿主拨轮：前拨轮 → 快门速度 = 1/2000（仅示意重绘，非固件参数）`；目标切换：`前拨轮目标 → 白平衡（宿主指派）`。
- 测试（无 Tk 根可跑）：`tests/test_ui_hostdials.py` 纯逻辑 + `TkApp.__new__` 接线（通过伪 Canvas/标签；不创建 Tk 根），覆盖独立 target、turn、循环、重置、angle、状态文案；更新 `test_ui_hostparams` 的 Tk 接线为 v23。
- DoD：给两个假 `HostDials` 状态；`RealStatusSource.turn_host_dial` 的 PNG 与 `render_status(values=...)` 一致；真窗口 CUA 截图有两只拨轮；真实鼠标/滚轮/拖动/轮心各至少 1 次（hash 记录）；测试绿；报告 `_analysis/m80_hostdials.md`；提交。

### M81 — 参数台按组改版 + 帮助/run_ui 文案
- Tk 参数台 `ttk.Notebook` 5 组：`曝光`(5) / `测光·对焦`(2) / `色彩·效果`(4) / `画质`(3) / `驱动·闪光`(2)；每项一行 `label − 值 +`（值与拨轮同步）；窗口常驻 `恢复手册示例` 按钮（重置 16 个值；日志/状态说明 `已恢复 16 项手册示例`）；保留 v22 的参数表 `−/+` 与滚轮（值 Label `<MouseWheel>`）。
- 窗口标题/说明：`参数调节（宿主演示；点 −/+ 或滚轮；只重画本窗口 Status/Live View 示意值，不写入固件/机内状态）`；新增拨轮区明确 `目标可循环 16 项；轮心=重置所控参数；默认 前→快门速度、后→光圈`。
- `key_help_text`/`REALSCREEN_KEY_LEGEND`：把 v22 的『弧线/拨盘只是手册图元（装饰，不可点）；下方参数台可直接改曝光参数』改为『屏幕上的弧线仍是手册图元（不可点）；请用下方虚拟前/后拨轮与参数台（宿主演示）』；补两句拨轮操作。保留旧测试关键子串（`不可点`、`参数调节`）。
- `run_ui.py` 顶部 docstring/`--realscreen` help/启动 mode 行：由 v22 的『参数调节台』改成 v23『16 参数 + 独立前后虚拟拨轮（宿主演示）』；不夸大。
- 测试：更新 `test_ui_realscreen` 对帮助/help 文案的断言（若必要）；新增组/参数台接线测试。
- DoD：窗口截图（CUA）看到 5 组 tabs 与拨轮；`--selfcheck` 过；docstring 与 mode 行无旧 v22 独占文案；测试绿；报告 `_analysis/m81_ui_groups_help.md`；提交。

### M82 — 曝光模式 × E-Dial 默认绑定（拉伸，P2；时间不够→如实记未做）
- 目标：`exposure_mode` 的 8 个值；每个模式的『前 / 后』默认目标按手册 A4 默认表**简化**：`P→前快门/后光圈`、`Sv→前无/后ISO`、`Tv→前快门/后无`、`Av→前无/后光圈`、`TAv→前快门/后光圈`、`M→前快门/后光圈`、`B→前无/后光圈`、`X→前无/后光圈`；`无` 用 `target=None`（显示 `（本模式默认未指派）`，turn no-op）或直接不自动套用。
- UI：`套用本模式默认` 按钮 + `切换曝光模式时自动套用` 可勾选（默认关，防惊扰）；`绿键` 说明（手册：复位/ISO AUTO）只放帮助，不做假按键。
- 文档写明：这是**手册默认表的宿主简化**（《E-Dial Programming》的 Q/R/M 原表中 M=绿键，本项目不做真绿键；Program Shift/Program Line 等语义不模拟）；不宣称完整复刻 A4 菜单。
- DoD（若做）：`tests/test_ui_hostdials.py` 覆盖 8 模式；截图/状态；报告；提交。若未做：收口 §未做 如实写 `未做，不阻塞 v23.0 的 P0`。

### M83 — 验证、独立复核、收口
- 全量：`sandbox_gate.py`（期望 541+ 新测试全 passed；记录耗时/AV 行数/skip）；`verify_evening.py`；`consistency_check.py`；`m41_doc_audit.py`（目标仍 162/162/0）；`run_ui.py --selfcheck`；`run_demo.py --fast`。
- 真实窗口：CUA 截图（窗口全貌 + 关键局部）；真输入（Win32 鼠标点击/滚轮；若可行拖拽）；记录 before/after PNG sha 与渲染比对；存 `docs/images/k3ii-realscreen-window-v23.png`。
- 独立复核：用子代理只读审 diff / 文件；修发现的问题后再终检。
- 文档：`docs/PENTAX-K3II-当前入口-v23.0-2026-12-19.md`、`PENTAX-K3II-收口-v23.0-2026-12-19.md`、`PENTAX-K3II-自主推进-v23.0-2026-12-19.md`；README 顶部首段与 `**N 项**` 同步；审计文档顶部追加 v23 摘要；旧 v22 入口加被取代横幅（不删旧文）；doc audit 不新增未解释 E54 旧词。
- clean-clone（可选但争取）：`git archive` 到 `_audit_cleanclone_v23_final`；collect/selfcheck/focused/fast/demo；报告 `_analysis/m83_clean_clone_v23_final.md`。
- 收口：树 clean、python 0、删 `debug.log`；goal `update_goal complete`（只有 DoD 满足时）；给用户中文汇报：做了什么/证据/边界/未做/下一步。
- 不做 soak（未改引擎/固件；v21 e67 3/3 仍是引擎稳定性证据）→ 收口如实写明。若时间富余可另起 e68，但非 DoD。

---

## 5. DoD 总表（按此验收）

| # | 判据 | 证据 |
|---|---|---|
| D1 | 16 参数目录 + 5 组 + 默认/步进/clamp/reset 行为 + `liveview_overrides` 映射 | 单测 + `m79` 报告 |
| D2 | 默认渲染逐字节不变（Status/LiveView/Info/Control Panel A·LV·C/Playback；v22 hash 对照） | hash 测试 + 报告 |
| D3 | 每个新参数 changed 后有可见屏幕效果（文本/注记）且未改时无额外文字 | 逐项 `_texts` 测试 |
| D4 | 独立前/后拨轮：各自 target/读数/旋转；滚轮、横向拖动、轮心重置、目标循环、目标恢复默认均工作 | 纯逻辑测试 + Tk 接线测试 + CUA/真输入 |
| D5 | 参数台 5 组 tabs + −/+ + 滚轮 + 全局恢复；拨轮与参数表双向同步 | Tk 接线测试 + 截图 |
| D6 | 帮助/`run_ui` 文案与 v23 一致；`key_help_text` 说明拨轮；`不可点`/`参数调节` 旧断言仍满足 | 测试 + grep |
| D7 | 新测试后全量 `sandbox_gate` 全绿（0 skip）；verify_evening 全 OK；doc audit 162/162/0；consistency 一致；selfcheck；demo | 日志文件 |
| D8 | 独立复核已完成，发现的问题修正或记未修；无虚假“通过” | `_analysis/m83_review...md` |
| D9 | 入口/收口/记录/README/审计摘要/旧入口横幅；计数自洽 | doc audit + consistency |
| D10 | 最终提交 + 树 clean；goal complete；给用户中文汇报 | git log/status；final |
| D11（拉伸，非阻塞） | M82 曝光模式 × E-Dial 默认绑定 | 若未做，收口 §未做 明写 |

---

## 6. 实施顺序 / 配速（相对 T0=2026-12-19 01:35 本机，可按实际提前）

| 步 | 内容 | 预估 | 关口 |
|---|---|---|---|
| M78 | 普查 + 计划 + goal + 基线记录 | 0:00–0:30 | 文件落盘、goal active |
| M79 | HostParams v2（16 项）+ render（status/lv）+ 测试 | 0:30–1:40 | focused 绿、默认 hash 不变 |
| M80 | HostDials 纯逻辑 + Tk 拨轮 + 测试 | 1:40–3:00 | 接线单测绿、静态检查 |
| M81 | 5 组 tabs + 帮助/run_ui + 接线测试 | 3:00–4:00 | focused 绿、截图 |
| M82 | 曝光模式 × E-Dial 默认（拉伸） | 4:00–4:40 | 可跳 |
| M83 | 全量 gate / verify / 真输入 / 复核 / 文档 / clean-clone / 收口 | 4:40–6:00 | 全部 D 项 |

**优先级（冲突时按此砍）**：M79 → M80 → M81 → M83 → M82。M79/M80 是 P0，缺一不可；M81 是 P0（组 tab 可降级为单列但拨轮/参数必须接线）；M82 是 P2 拉伸。若时间耗在门禁上，先保证据齐全、如实记录，不以「还没跑完」当通过。

---

## 7. 风险 / 回滚

| 风险 | 预防/处置 |
|---|---|
| 16 参数改动把默认 hash 弄坏 | 任何新绘制只对 `changed` 生效；`--fast` 跑 after each patch；默认 hash 列在 §5 用测试锁住；失败先回退当前文件编辑再查 |
| `PARAM_ORDER` 变化破坏 v22 旧测试/文档数字 | 只更新 `test_ui_hostparams.py` 的 v22 契约断言为 v23；其它测试文件不改（除帮助断言如果必须）；最终 consistency 同步 |
| Tk 布局超屏/鼠标穿透/旧 Tk 无 scroll | 2560×1440 屏；窗口自适应；没把必需操作藏 in scroll；测试不依赖真实 Tk 布局；以 CUA 截图核验 |
| Tk `ttk.Notebook` 在无 ttk theme 下来？Windows 原生有 ttk 默认 | 用 `from tkinter import ttk`；不行就降级为 OptionMenu/标签条（记未做） |
| 真鼠标点击 Tk 失效（历史坑） | 用 Win32 `mouse_event` + 置前 + 命中守卫（v22 已成功）；CUA 截图只做观察；`w.click` 对 Tk 无效 |
| 时间超/中途中止 | 不提交半成品源码；保留 worktree 记录；收口如实写 `未完成`；goal 不 complete |
| 过度宣称 | 所有文字带『宿主演示』『示意值』『不是固件/机内状态』；不写『达到 GFX』；census 与 K-3 II 同表对照 |
| 误改同行正在编辑的文件 | 本轮主要 lead 操作；subagent 只写 `_analysis/m78...` 读只读；修改前 git status 查 |

---

## 8. 相关文件地图（更新后）

- 计划/记录：本文件；`docs/PENTAX-K3II-自主推进-v23.0-2026-12-19.md`；`docs/PENTAX-K3II-收口-v23.0-2026-12-19.md`；`docs/PENTAX-K3II-当前入口-v23.0-2026-12-19.md`。
- 普查/报告：`_analysis/m78_gfx_controls_census.md`、`m79_hostparams_v2.md`、`m80_hostdials.md`、`m81_ui_groups_help.md`、`m83_clean_clone_v23_final.md`、`m83_review...md`。
- 代码：`k3ii/ui/hostparams.py`（16 项）、`k3ii/ui/hostdials.py`（新）、`k3ii/ui/realscreen.py`（默认值读取/注记）、`k3ii/ui/app.py`（拨轮 + tabs + 接线）、`k3ii/ui/keylabels.py`（帮助文案）、`run_ui.py`。
- 测试：`tests/test_ui_hostparams.py`（v23 更新）、`tests/test_ui_hostdials.py`（新）、`tests/test_ui_realscreen.py`（仅必要文案/白名单）。
- 截图：`docs/images/k3ii-realscreen-window-v23.png`（CUA 窗口）；视需要局部。

---

## 9. 执行追记（收口时填）

> 实际执行时刻（本机 Asia/Shanghai）：T0 ≈ 01:35（用户消息 01:33；01:40:47 基线实测）；实现 01:44–02:14；外部真实交互 02:04–02:06；02:16 会话重置；02:23 恢复并按新指令重设目标/重跑；02:24–02:32 修前全量 gate（552 passed / 418.96 s / 四项 452.4 s / AV 148）；02:24–02:31 独立复核；02:33–02:35 复核修复（+2 tests）；02:36–02:43 终检全量 gate（**554 passed, 0 skipped, 1 warning / 384.70 s；四项 417.4 s；AV 148；exit 0**）；**v23.0 收口 ≈ 02:43**。
>
> 交付/判据：M78 census+计划 ✔；M79 参数 16 项/5 组 ✔；M80 双拨轮（纯逻辑 + Tk）✔；M81 分组参数台/帮助/run_ui ✔；M82 E-Dial 默认表 ✔（提前完成）；M83 全量门禁/复核/截图/文档/clean-clone ✔。测试 **541→554**（+13：hostparams 5→8、hostdials 新增 10）；focused 49（31+8+10）；无字体 44+5；collect 554（源 def 540）。默认 hash 全同 v22。复核 `reviewer-v23` 无 Blocker，M1/m1/m2/m3 全修并回归，Nit n1/n2/n3 修，n4/n6 记录/改措辞。
>
> 未做/边界：宿主演示；不写固件/检查点；Control Panel/Playback 未动态化；EV 条/图标不随 ev；M 绿键/Program Shift/Program Line 未做；未重跑 soak（未改引擎；v21 e67 3/3 仍引擎证据）；真输入证据为外部用户交互（非我方自动 CUA 点击），最新构建 CUA 只读截图 + 隐藏 Tk smoke + 接线单测。
>
> 提交链：`8abbe25`（v22 收口）→ v23 提交（代码+测试+文档；见 `git log`）→ 文档收口提交（若拆分）。clean-clone：`_analysis/m83_clean_clone_v23_final.md`。之后 02:43+ 转入 v24.0（窗口显示功能）——见 v24.0 计划/记录。
