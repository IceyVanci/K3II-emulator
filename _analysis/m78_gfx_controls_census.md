# GFX100S 参考完成度实测普查（m78）

**PENTAX K-3 II 模拟器 v23.0 长程计划 · 参考 GFX100S 项目的完成程度（只读实测）**

| 项 | 值 |
|---|---|
| 实测对象 | `F:\gfx100s-emulator\gfx100s-emulator-main`（本机快照；根目录无 `.git`） |
| 工作目录 | `F:\gfx100s-emulator` |
| 实测时间 | 2026-12-19（UTC+8） |
| 本文文件 | `F:\gfx100s-emulator\pentax\_analysis\m78_gfx_controls_census.md` |
| 写入范围 | 只写本文件；未改动其它文件；未运行 Gradle 构建或测试套件 |

路径约定（以下路径均相对快照根 `F:\gfx100s-emulator\gfx100s-emulator-main\`）：

- `DM/` = `desktop/src/main/kotlin/com/github/nyabanban/fuji/emulator/desktop/`
- `DT/` = `desktop/src/test/kotlin/com/github/nyabanban/fuji/emulator/desktop/`
- `C/` = `components/`

> 口径：所有数字均为本次读取本机文件后的实测；测试数量是静态 `@Test` / 文件计数，不是通过率。**未启动模拟器、未执行 Gradle 测试**；文中 E2E 的“测什么”只是源码阅读摘要，不构成“已验证通过”的声明。

## 0. 关键数字速查

| 指标 | 实测结果 |
|---|---:|
| 全仓 `.kt` | 969 文件 / 16,397,737 B / 312,891 行 |
| `desktop/src/main` `.kt` | 90 文件 / 1,877,883 B / 37,559 行 |
| `desktop/src/test` `.kt` | 123 文件 / 2,777,077 B / 51,822 行（另有 1 个 `.java` 文件） |
| `components/` 顶层目录 | 49 个（递归 1,191 个目录） |
| 版本 | `0.3.0`（`build.gradle.kts:17`；`docs/CHANGELOG-v0.3.0.md:1`） |
| `CameraInputAction` | **36 个**（手册 `USER_MANUAL.md:142` 写“35 actions” → 不一致） |
| `GamepadInput` | **26 个**；默认映射 **21 个动作 / 25 个输入**；最多 **4** 个手柄槽 |
| `ShootingControlsState` | `MODE_DIAL_SLOTS` = 10，`FOCUS_MODES` = 3 |
| 机身主题 / UI 主题 / 界面语言 | **4 / 5 / 6** |
| 镜头目录 / 滤镜槽上限 | **12 / 12**（滤镜元素 TYPE_ID 6 个） |
| 3D 场景快捷 preset | **6**（`README.md:62` 写 5；手册列 6） |
| HTTP API | 默认 `127.0.0.1:8787`；OpenAPI 3.1.0；27 paths / **39 operations** |
| desktop 测试 | 123 个 `.kt` + 1 个 `.java` 测试文件；`@Test` **534** 处（Kotlin 531 + Java 3） |

---

## 1. 规模与版本

### 1.1 统计口径与复核命令

- 枚举：`Get-ChildItem -Recurse -File -Filter *.kt`；字节取 `File.Length`；行数逐文件 `[IO.File]::ReadAllLines($f.FullName).Count`。
- main / test 分类：全仓按路径含 `\src\main\`、`\src\test\`；另单列 `desktop\src\main\`、`desktop\src\test\`。
- 全程未跑 Gradle，因此 `.kt` 统计包含所有源码（含测试）文件本体，不包含构建产物。

~~~powershell
$T = 'F:\gfx100s-emulator\gfx100s-emulator-main'
$all   = Get-ChildItem -LiteralPath $T -Recurse -File -Filter *.kt
$dmain = $all | Where-Object { $_.FullName -match '\\desktop\\src\\main\\' }
$dtest = $all | Where-Object { $_.FullName -match '\\desktop\\src\\test\\' }
# 文件数：$all.Count；字节：($all | Measure-Object Length -Sum).Sum
# 行数：foreach ($f in $all) { [IO.File]::ReadAllLines($f.FullName).Count } 累加
(Get-ChildItem -LiteralPath (Join-Path $T 'components') -Directory).Count            # 49
(Get-ChildItem -LiteralPath (Join-Path $T 'components') -Directory -Recurse).Count # 1191
~~~

### 1.2 实测结果

| 范围 | `.kt` 文件数 | 字节 | 行数 |
|---|---:|---:|---:|
| 全仓合计 | 969 | 16,397,737 | 312,891 |
| 全仓 `src/main` | 490 | 8,999,634 | 174,135 |
| 全仓 `src/test` | 479 | 7,398,103 | 138,756 |
| 桌面应用 `desktop/src/main` | 90 | 1,877,883 | 37,559 |
| 桌面测试 `desktop/src/test` | 123 | 2,777,077 | 51,822 |

校验：490 + 479 = 969；8,999,634 + 7,398,103 = 16,397,737；174,135 + 138,756 = 312,891。

- **test 文件数**：`desktop/src/test` 下 123 个 `.kt` 测试文件，另有 1 个 `.java`（`desktop/src/test/java/.../audio/NativeAudioBridgeTest.java`，85 行，3 个 `@Test`），共 **124 个测试文件**。全仓 `src/test` 的 `.kt` 为 479 个。
- **测试注解**：`desktop/src/test` 的 `.kt` 中共 531 处 `@Test`（114/123 个 `.kt` 文件含 `@Test`）；Java 文件另有 3 处，合计 **534**。未见到 `@ParameterizedTest` / `@TestFactory`。按包分布（`.kt` 文件）：`desktop` 根包 99、`e2e` 10、`theme` 5、`input` 3、`tools` 2、`panels` 2、`qualification` 2。**32 个 `.kt` 文件名含 E2e/E2E**。这些是静态计数，不是通过数。
- **组件目录**：`components/` 下顶层目录 **49** 个（`battery` … `wm8962`，含 `soc-gpio`、`soc-adc`、`buttons`、`soc-isp` 等）；递归目录 1,191 个。

### 1.3 是否 v0.3.0 相关

**是。** 快照是 GFX100S v0.3.0 相关构建树：

- `build.gradle.kts:17`：`allprojects { ... version = "0.3.0" }`。
- `docs/CHANGELOG-v0.3.0.md:1`：标题记为 `# Changelog — v0.3.0 (2026-11-26)`（对应文档文件存在且 17,679 B）。
- `.github/workflows/build.yml:254` 的发布版本定义含 `0.3.0` 前缀。
- 反证：根 `README.md` 全文不含 `0.3.0`、也不含 `35 actions`；README 只称 “first public version”。因此“v0.3.0”判断来自构建脚本 + changelog，而不是 README。

---

## 2. 控件 / 输入完成度

### 2.1 `CameraInputAction`：实测 36 个，不是 35

`DM/input/InputBindings.kt:23-70` 的枚举逐条清点（按 `InputActionCategory` 分组）：

| 类别 | 数量 | 成员（按源码声明顺序） |
|---|---:|---|
| `SHUTTER_FOCUS` | 7 | `SHUTTER_HALF`, `SHUTTER_FULL`, `AF_ON`, `AE_L`, `FOCUS_MODE_CYCLE`, `FOCUS_NEAR`, `FOCUS_FAR` |
| `NAVIGATION` | 10 | `MENU_OK`, `DISP_BACK`, `PLAY`, `DELETE`, `Q_MENU`, `UP`, `DOWN`, `LEFT`, `RIGHT`, `JOY_PRESS` |
| `DIALS_LENS` | 10 | `FRONT_DIAL_CW`, `FRONT_DIAL_CCW`, `FRONT_DIAL_PRESS`, `REAR_DIAL_CW`, `REAR_DIAL_CCW`, `REAR_DIAL_PRESS`, `MODE_DIAL_CW`, `MODE_DIAL_CCW`, `ZOOM_IN`, `ZOOM_OUT` |
| `FUNCTION` | 5 | `DRIVE`, `FN1`, `FN2`, `FN4`, `MOVIE_MODE` |
| `VIEWFINDER_POWER` | 4 | `VIEW_MODE`, `EYE_SENSOR_TOGGLE`, `EVF_WINDOW_TOGGLE`, `POWER_TOGGLE` |
| **合计** | **36** | 7 + 10 + 10 + 5 + 4 = 36 |

**“35 actions”在哪里、是否一致：**

- 该说法**不在根 README.md 中**（`README.md` 没有 `35 actions` 字样，全文唯一的 `35` 命中与动作无关）。全仓检索 `35 actions` 唯一定位：`docs/manual/USER_MANUAL.md:142`（“bind any of the 35 actions”）；另英文手册之外未见同句。
- 代码不是 35：`InputBindings.kt:28-69` 共 **36** 条枚举项，其中 `POWER_TOGGLE` 是第 36 项（第 69 行，注释说默认从不绑定）。
- `InputBindingsDialog.kt:296-297` 按 `InputActionCategory.entries` 遍历，`actions = CameraInputAction.entries.filter { it.category == category }`，`305-319` 为每个 action 生成一行（键盘、手柄、两个清除键）——**没有排除任何 action**。`DT/input/InputBindingsDialogTest.kt:64` 也遍历 `CameraInputAction.entries` 并断言每个 action 的四个按钮存在。
- **结论**：当前快照 `CameraInputAction` = **36**，手册写 35，**差 1、不一致**；不能从当前快照的“35”确定其对应哪个子集，故不臆测删掉哪个。可信数字以枚举源码 36 为准。

### 2.2 `GamepadInput` 与默认手柄映射

- `GamepadInput` 枚举（`InputBindings.kt:140-148`）：**26 个** —— `A/B/X/Y`（4）+ `LB/RB/BACK/START/L3/R3`（6）+ `DPAD_*`（4）+ `LS_*`（4）+ `RS_*`（4）+ `LT_HALF/LT_FULL`（2）+ `RT_HALF/RT_FULL`（2）。注：第一行 4 个按钮与其余同列写在一行，按成员数计为 26；若只按“每行 1 个枚举项”的次口径会误读。
- 默认手柄映射（`InputBindings.kt:304-329`）：**21 个动作、25 个输入**（4 个方向动作各绑 2 个输入，其余 17 个动作各绑 1 个；`LT_FULL` 留空，`InputBindingsTest.kt:64` 有 `assertNull(...LT_FULL)` 断言）：
  `RT_HALF→SHUTTER_HALF`、`RT_FULL→SHUTTER_FULL`、`RB→AF_ON`、`LB→Q_MENU`、`LT_HALF→DRIVE`；`UP→DPAD_UP+LS_UP`、`DOWN→DPAD_DOWN+LS_DOWN`、`LEFT→DPAD_LEFT+LS_LEFT`、`RIGHT→DPAD_RIGHT+LS_RIGHT`、`L3→JOY_PRESS`；`RS_LEFT→REAR_DIAL_CCW`、`RS_RIGHT→REAR_DIAL_CW`、`RS_UP→FRONT_DIAL_CW`、`RS_DOWN→FRONT_DIAL_CCW`、`R3→REAR_DIAL_PRESS`；`B→MENU_OK`、`A→DISP_BACK`、`X→PLAY`、`Y→DELETE`、`BACK→VIEW_MODE`、`START→FN1`。
  与 `USER_MANUAL.md:146-152` 的描述逐项一致。
- 最多 **4** 只手柄：`GamepadSelection.MAX_SLOTS = 4`（`InputBindings.kt:197`，slot 0..3；支持 auto / slot / 按名字 pin，select 解析见 199-211）。默认死区 `0.28`（范围 `0.10..0.50`，286-288 行）；两段扳机默认开启，`triggerFullThreshold = 0.65`（`0.40..0.95`，291-293 行），`RT_HALF_THRESHOLD = 0.25`（294 行）。`USER_MANUAL.md:145-147` 也写这些数值。
- 键盘快捷键默认**空**（`InputBindings.kt:301-302` `default()`；`InputBindingsTest.kt:29-36` `defaultKeyboardMapIsStrictlyEmpty`），需要用户在 Controls 里显式绑定；HOLD / STEP 语义见 `InputBindings.kt:20-21、28-69`。

### 2.3 `ShootingControlsState`：模式 10 槽，对焦 3 态

`DM/panels/ShootingControlsPane.kt:22-35`：

- `MODE_DIAL_SLOTS` = `listOf("P","S","A","M","C1","C2","C3","C4","C5","C6")` → **10 槽**（第 35 行）。
- `FOCUS_MODES` = `listOf("AF-S","AF-C","MF")` → **3 态**（第 34 行）。
- `ShootingControlsState` 还有 `movieMode: Boolean`（STILL/MOVIE）、`modeDial: String`（`"default"` 显示为 `P`，29 行）、`touchEnabled`；`fromSnapshot`（37-92 行）从 `buttons.movieMode`、`soc-gpio.effectiveFocusMode`（缺省时由 `input7` 位反推）、`soc-adc.modeDial`、`rear-touch-ic` 汇总。— 它只是**只读投影**，写回仍走各组件设置。
- 另有 `CameraStudio.MODE_DIAL_CHOICES` 11 项 = `"default"` + 上述 10 槽（`DM/panels/CameraStudio.kt:3412`）；UI 的快速选择/右键菜单用 11 项，`MODE_DIAL_SLOTS` 用作 10 个按键切换行。

### 2.4 `USER_MANUAL.md:116–153` 逐项核对（`Physical Controls, Dials, Shutter, Covers & Input Bindings`）

- **模式转盘（手册 121 行）**：滚轮悬停；旋转拖动（手册写 `-36°` / detent）；右键直接跳槽；或 Controls 面板选择。
  源码：滚轮 `CameraStudio.kt:2254-2260`；旋转拖动 `2201-2246`（角度累加 `MODE_DIAL_DRAG_DEG`，另有 `MODE_DIAL_DRAG_PX` 轴向 fallback）；右键 `2261-2283`（`MODE_DIAL_CHOICES` 11 项菜单 + “Open ADC” 项）；左键单击无拖动 = 前进 1 槽 `2177-2185`。实际拖动触发阈值是 **22°**（`CameraStudio.kt:3422`）、16 px fallback（3421）；`-36°` 是主题视觉转角间距（`panels/gfx100s/catalog.json:1107-1118`：P 0 / S 36 / … / C6 −36），两者不矛盾但数值不要混。
- **`S/C/M` 对焦拨杆与 `STILL/MOVIE`（122 行）**：鼠标点击、拖动或滚轮均可。
  源码：`CameraStudio.kt:2555-2561` 对焦拨杆滚轮；`2562-2575` 右键三态菜单；`2606-2609` 左键循环；`2705-2723` 拖动（`BODY_LEVER_DRAG_PX=12`，3423 行）。`STILL/MOVIE` 滚轮 `2577-2583`、水平拖 `2725-2731`（阈值 10 px，3424 行）、点击切换走 `setMovieModeFromStudio`；由 `buttons.movieMode` 的 `GPIO(7,5)` / latching 状态承载。
- **前/后命令拨轮（123 行）**：悬停滚轮或水平拖动步进 detent；点击拨轮中心 = 按下 `frontDialPress` / `rearDialPress`（手册称固件用于 F↔ISO、SS/ISO 切换等）。
  源码：滚轮 `CameraStudio.kt:2541-2554`；水平拖动 `2676-2703`（6 px 起拖阈值 `BODY_DRAG_THRESHOLD_PX`，每 14 px 一步 `BODY_DIAL_DRAG_PX`）；按下保持 180 ms 后进入 momentary 按下 `2654-2662`；未拖动的短按 = `pulseMomentary` `2749-2758`；滚轮/拖动分别走 `stepFrontCommandDial` / `stepRearCommandDial`（2089-2144）。**这两条拨轮的主机路径就是向 `soc-gpio.frontDialDetents` / `soc-adc.rearDialDetents` 写累计值，不直接算曝光**（见第 3 节）。
- **双段快门 `S1/S2`（124-126 行）**：机身快门轻点给“经标定的 650 ms 快门脉冲”；半按 `S1` / 全按 `S2` 另有按钮矩阵、键盘快捷键与手柄模拟扳机。
  源码：`DM/panels/StudioShutter.kt:4-13` 的状态机 `IDLE/WAIT_FOR_CAMERA/HALF/CHECK_FULL/FULL/FULL_UP/HALF_UP` 在 guest tick 上按 `SCAN_TICKS=4.05M` 和 `HALF_TRAVEL_TICKS=13.5M` 等推进（119-143、183-189 行）；`CameraStudio.kt:2466-2504` 把 `shutterFull` 接到 `StudioShutter`。源码未出现字面量 `650`（见第 6 节“差异”）。
- **组合锁 / 多键 chord（127-128 行）**：右键、`Shift+Click`、锁图标或 Combo-Lock 模式可临时锁住 momentary 键，Unlock All / Release All 释放。源码有 `inputs.latchMode`、`toggleButtonLock`、`pulseMomentary` 分支（`CameraStudio.kt:2611-2620、2637-2639`）及 `StudioInputStateTest` 的 per-button lock 用例（`DT/StudioInputStateTest.kt:640`）。
- **机械盖板（129-130 行）**：左键点开/关左/右/底面的端口盖与 SD/电池仓门（手册该段无对应源码校验目标，不进一步展开）。
- **内置键盘功能键（136-139 行；本次问到的 “F8 等” 确认）**：`F6` = 切换 EVF Eye Proximity Sensor（Near ↔ Far）；`F7` = 按相机 `VIEW MODE`（按下/释放都派发；驱动 GPIO bank7 pin6）；`F8` = 显示/隐藏独立 Floating EVF 窗口。源码 `CameraStudio.kt:2286-2309` 的 `handleViewfinderKeyEvent` 三处 `KeyCode.F6/F7/F8` 一一对应（F8 `setEvfWindowVisible(!isEvfWindowShowing())` 在 2304-2307 行）。
- **自定义键盘（140-143 行）**：默认故意全空（防止在文本框/控制台输入时误触），点行捕获任意 key 或精确 modifier chord；`HOLD` 按住保持、`STEP` 每按一步且按住自动重复。源码 `InputBindings.kt` 的键匹配 `KeyBindingSpec.matches`（91-92 行）是精确 modifier 比较；`STEP` 的 `repeats=true` 在 47-56 行；默认空见 301-302 行。`Esc` 取消 / Clear All Keyboard 的行为在 `InputBindingsDialog.kt` UI 与 `InputBindingsDialogTest.kt` 测到（不逐行展开）。
- **多手柄与默认映射（144-152 行）**：见 2.2 节；4 槽、XInput/evdev、Auto/Slot/Pin、死区 0.10–0.50 默认 0.28、RT 0.25/0.65、两段开关全部有源码对应（`InputBindings.kt:197、286-299、304-329`），且与 `USER_MANUAL.md:145-152` 一致。

---

## 3. 拨轮在源码里的真实处理

### 3.1 前拨轮（Front Command Dial）— `components/soc-gpio`

文件：`C/soc-gpio/src/main/kotlin/com/github/nyabanban/fuji/emulator/components/gpio/GpioFactory.kt`。

- **设置**：`GpioFactory.kt:60-61` 定义 `frontDialDetents`，整型，默认 `0`，范围 `-10000..10000`，`live=true`；描述为累计前拨轮 detent 步数（+CW / −CCW），自动步进 `GPIO(1,2)+(1,3)` 的 Gray 正交相位。
- **编码/时序**：`GpioFactory.kt:39-48` 的 DAT 注释与常量：`phase = ((GPIO(1,2) << 1) | GPIO(1,3)) & 3`；CW 循环 `0 → 2 → 3 → 1 → 0`（`FRONT_DIAL_CW_CYCLE`），CCW 反向；每相位保持 `FRONT_DIAL_STEP_TICKS = 4,050,000` ticks（约 75 ms @ 54 MHz）。注释明确写“固件周期扫描拨轮 GPIO……每一步 1:1 无混叠”。
- **状态机**：`GpioFactory.kt:239-259` `syncFrontDialFromConfig` 读 `frontDialDetents` 的差值 → 首次从当前 Bank1 pin2/3 初始化 Gray index → 入队 `frontDialPendingSteps`，并启动下一步；`316-331` `beforeInstruction` 到期每 4.05M ticks 走一步；`478-484` `applySettings` 在变更后调用同步；`654-661` 把 `frontDial` 快照（active / cycleIdx / pendingSteps / deadline / lastDetents）写入状态。
- **供固件读**：`GpioFactory.kt:537-543` 的 `read` 在 `frontDialActive` 时把 `FRONT_DIAL_CW_CYCLE[frontDialCycleIdx]` 的 bit1/bit0 写入 Bank 1 pin2/3 的输入电平，客户固件从 GPIO 输入寄存器读到 Gray 序列。

**不是独立设置的事实**：`frontDialPress` 不在 `soc-gpio` 的 `Setting` 里，而是 `buttons` 组件的瞬时布尔键：`C/buttons/.../ButtonsFactory.kt:75-81` 键表（含 `frontDialPress`），`keyBit` 位 16 在 `101`；`C/soc-gpio/.../GpioFactory.kt:103-110` 的 v6 profile 才加入 `frontDialPress`/`fn4`/`focusStickPress`；其接线在 `catalog/compiled/gpio-buttons-v6.properties:9`：`frontDialPress=2,2,true`（Bank 2 Pin 2，active-low）。`GpioFactory.kt:515-523` 在读取输入时遍历 `bindings`，将 `buttons.pressed(key)` 按 `activeLow` 套到对应 pin 上。发布配置默认启用 v6：`tools/release/component-configs/soc-gpio/soc-gpio.yaml:18`（`profile: "gfx100s-2.13-gpio-buttons-v6"`）。

### 3.2 后拨轮（Rear Command Dial）— `components/soc-adc`

文件：`C/soc-adc/src/main/kotlin/com/github/nyabanban/fuji/emulator/components/adc/AdcFactory.kt`。

- **设置**：`AdcFactory.kt:42` `rearDialPosition`（整型 `-1..3`，`-1` = 默认/不覆盖；0..3 是 2-bit Gray 相位）；`AdcFactory.kt:43` `rearDialDetents`（整型 `-10000..10000`，默认 0，live=true，自动步进 CH7/CH11 Gray 正交）。另有 `modeDial`（37 行）是 ADC CH5 的 11 选（`default` + `M/C1..C6/P/S/A`），不是命令拨轮。
- **2-bit Gray 与采样**：`AdcFactory.kt:22-28`：`REAR_DIAL_CW_CYCLE = intArrayOf(0, 1, 3, 2)`；Gray 状态 = `(ch7 << 1) | ch11`；低/高采样值 `500 / 3500`；最小保持对数 `REAR_DIAL_MIN_HOLD_PAIRS = 3`；注释称 DAT 中解码器在 `0x0123FEF8`。
- **状态机**：`AdcFactory.kt:323-348` `syncRearDialFromConfig`——若 `rearDialPosition ∈ 0..3` 则直接设相位并清 pending；否则对 `rearDialDetents` 差值入队 `rearDialPendingSteps`。`349-358` `advanceRearDialIfDue`：累计观察满 3 对后才进一步。`359-367` `recordRearDialObservation` 需 CH7、CH11 都被采样到。`414-422` `sampleRearDialChannel` 按相位 bit 输出 500 或 3500，`445-493` 的 `beforeInstruction` 在 ADC 转换时（472-488 行）推进/采样并记录观察。
- **`rearDialStep` 是什么**：`soc-adc` 的 `DESCRIPTOR` 设置表（`AdcFactory.kt:30-48`）**没有** `rearDialStep`；全仓检索它只在 HTTP API 文档/OpenAPI 与 `runtime/ControlServer.kt` 出现。`runtime/src/main/kotlin/com/github/nyabanban/fuji/emulator/runtime/ControlServer.kt:735-744` 的 `POST /api/adc` 把相对 `rearDialStep`（−1000..1000）加到当前 `rearDialDetents`（clamp ±10000），并（若未同时给 `rearDialPosition`）把位置设为 −1。它是 **API 别名**，不是组件设置键。
- **`rearDialPress`**：同样在 `buttons`（`ButtonsFactory.kt:75-81`、`keyBit=11` 在 96 行）；v3 起才进 GPIO 绑定键集（`GpioFactory.kt:106`）；v6 接线 `catalog/compiled/gpio-buttons-v6.properties:12`：`rearDialPress=0,13,true`（Bank0 Pin13 active-low），v3 文件第 5 行相同。`GpioFactory.kt:515-523` 在 GPIO read 时映射 `buttons.pressed("rearDialPress")`。

### 3.3 输入链：GFX 是让固件消费，不是宿主直接算曝光

1. **主机动作路由**：`DM/input/CameraInputDispatcher.kt:62-79` 把 `FRONT_DIAL_CW/CCW` → `studio.stepBindingFrontDial(±1)`，`REAR_DIAL_CW/CCW` → `stepBindingRearDial(±1)`，`MODE_DIAL_CW/CCW` → `stepBindingModeDial(±1)`；`11-28` 把 `FRONT_DIAL_PRESS` / `REAR_DIAL_PRESS` 映射为 `buttons` 键 `frontDialPress` / `rearDialPress`（`CameraStudio.kt:1642-1644` 转给 `step*CommandDial`）。
2. **主机只写外设累计量**：`CameraStudio.kt:2117-2144` `stepFrontCommandDial` → `sendSettingValue("soc-gpio", "frontDialDetents", next)`（2128 行）；`2089-2116` `stepRearCommandDial` → `sendSettingValue("soc-adc", "rearDialDetents", next)`（2100 行）；边界 ±10000（`3414-3417`）。`stepModeDial`（2079-2088 行）轮转 `MODE_DIAL_CYCLE` 写 `soc-adc.modeDial`。
3. **固件消费**：`GpioFactory.kt:42` 注释“Firmware scans dial GPIO periodically”；`AdcFactory.kt:22-24` 注释相应固件解码器地址；最终是客户固件读 GPIO 输入寄存器 / ADC 采样并更新相机 UI。`README.md:60` 写 `0 firmware binary patches`；`USER_MANUAL.md:11` 也明确不解释固件内曝光模式、胶片模拟、菜单（原厂固件自己处理）。
4. **GFX E2E 的结果是固件渲染后的像素变化**：`DT/FrontDialAndBodyControlsE2eTest.kt:251-322` 在 A 模式下用前拨轮 CW/CCW 后比较**主机抓到的 Main LCD / Shoulder LCD 像素**（A 模式 F 值、按 `frontDialPress` 后 HUD 由 F→ISO、P 模式再调 ISO），并在 347-355 行断言零 MMIO fallback。不是宿主自己设置 ISO/光圈。对 `desktop/src/main` 搜索 `whiteBalance`、`filmSimulation`、`exposureCompensation`、`isoValue` 均为 0 命中——主机没有独立的曝光/白平衡模型。
5. **与 K-3 II 宿主演示的差别**：GFX 的参考价值在“**输入 → 虚拟外设电气状态 → 固件读 → 固件 UI 反馈**”这条仿真闭环；它不采用“宿主自己解释按键并直接改曝光/场景状态”的做法。K-3 II 若要照搬，只能借交互与架构（独立拨轮、手势、绑定、显示），照抄其“让固件消费”的路线可能会放大自身无需承担的固件/外设范围。

---

## 4. 可调 / 可操作面广度

### 4.1 数量清单（全部实测）

| 面 | 实测 | 证据（文档行 / 源码行） |
|---|---|---|
| 机身主题（Body） | **4** 内置：`origin`（GFX100S / 6 面）、`hasselblad-x2d2`、`hasselblad-907x`、`compact-rangefinder`。源码 `BodyTheme.kt:275-317` 是 `originTheme` + `BUILTIN_PACK_IDS` 3 个；resources 下只有 3 个 pack 目录 + `shared`（`origin` 由 `panels/gfx100s` 代码装配），按目录数容易少算成 3。 | `USER_MANUAL.md:93-98`；`README.md:61` / `README.zh-CN.md:61`；`DM/theme/BodyTheme.kt:275-317` |
| UI 主题 | **5**：`origin` + `nordic-minimal` / `daylight-studio` / `vintage-brass` / `olive-field`（`origin` 用基础 `panel.css`，后 4 个为 `themes/ui/*.css` overlay）。 | `DM/theme/UiTheme.kt:132-183`；`USER_MANUAL.md:102-107` |
| 界面语言 | **6**：`en` / `zh_CN` / `ja_JP` / `de_DE` / `fr_FR` / `es_ES`；`i18n/messages_*.properties` 6 个文件。 | `USER_MANUAL.md:112`；`HTTP_API.md:133-134`；`desktop/src/main/resources/i18n/` |
| 镜头 | **12** 个 `lenses/` 目录：6 支原生 GF（gf20-35、gf32-64、gf45-100、gf50、gf63、gf110）+ 3 个转接环（Fringer EF-GFX、M42-GFX、Hasselblad V-GFX）+ 3 支转接镜头（Canon EF85mm f1.4L、Takumar 50mm f1.4、Zeiss Planar 80mm f2.8）。 | 实测 `lenses/` 目录 12；`USER_MANUAL.md:162-172`；`README.md:62` |
| 滤镜栈 | **12 槽**上限 `OpticalFilterSlotCodec.MAX_SLOTS = 12`；内置 **6** 个元素 `TYPE_ID`：`nd`、`bokeh-mask`、`star`、`black-mist`、`gnd`、`uv`。 | `component-api/.../api/OpticalFilter.kt:553-555`；`C/optical-filter/.../OpticalFilterElements.kt:73,206,458,674,882,1189`；`USER_MANUAL.md:197-205` |
| 3D 场景 preset | **6** 个 `PRESET_CHIPS_3D`：`scene://qr-ball`、`scene://mona-lisa`、`scene://milk-frog`、`scene://depth-studio`、`scene://star-bokeh`、`scene://bokeh-city`。**README 写 5 并漏 `bokeh-city`**；手册 217-221 行列 6 个。`CHANGELOG-v0.3.0.md:70` 还提 `scene://resolution-chart`，但当前 preset 列表没有它，故不计入 6。 | `DM/panels/SourceSelectorPane.kt:224-273`；`README.md:62`；`USER_MANUAL.md:217-221` |
| 2D / 外接输入 | 4 个 `PRESET_CHIPS_2D`（`test-qr.jpg`、`screen://primary`、`webcam:default`、`tcp://127.0.0.1:9555`）；手册按 5 类：静态图、FFmpeg 本地视频、屏幕/游戏采集、webcam、RTSP/TCP 网络流。 | `SourceSelectorPane.kt:275-282`；`USER_MANUAL.md:223-231` |
| 手柄 | 最多 **4** 槽（`MAX_SLOTS=4`）；26 个 `GamepadInput` 枚举；默认 21 动作 / 25 输入；死区 0.28，RT 全压 0.65。 | `InputBindings.kt:197,286-299,304-329`；`USER_MANUAL.md:145-152` |
| 音频 I/O | **5** 个输入源：Input Off、Host Microphone、System Output Loopback、3D Scene Spatial Audio、440 Hz Test Tone；48 kHz 立体声 PCM；Target Latency 10..500 ms。 | `USER_MANUAL.md:278-291` |
| 双 SD | **2** 槽；**3** 种后端模式 `directory / qcow2 / raw`（4 GiB FAT32）；热插拔/写保护可在线切。 | `USER_MANUAL.md:248-256` |
| 5 轴 IBIS / 姿态 | **4** 个方向预设（Landscape 0°、Portrait +90°、Portrait −90°、Inverted 180°）；可调 Roll/Pitch 与微抖。 | `USER_MANUAL.md:237-242` |
| 手动章节 | **12** 章（目录 17-28 行）：Launchers、Themes、Controls、Lenses、Filters、Scenes、IBIS、SD、NOR/Diagnostics、Audio、Performance、Troubleshooting。 | `USER_MANUAL.md:15-28` |
| 主机曝光/模式/聚焦 | 模式拨盘 10 槽、对焦 3 态、STILL/MOVIE 2 态；**没有** host 的 `whiteBalance` / `filmSimulation` / `exposureCompensation` / `isoValue` 设置键（检索 0）；曝光值、白平衡、胶片模拟、机内菜单由原厂固件自己消费输入后处理。 | `ShootingControlsPane.kt:34-35`；`USER_MANUAL.md:11`；`README.md:60`；`desktop/src/main` grep 0 |
| HTTP Control API | 默认 **8787**；`127.0.0.1` loopback；OpenAPI **3.1.0**、**27 paths / 39 operations**；文档称 39 endpoints（业务路由 4+3+11+6+13=37 + 2 个自描述 `/api/openapi.json`、`/api/docs`）。 | `configurations/jvm/emulator.yaml:3`；`docs/api/HTTP_API.md:20-24,63,141`；`docs/api/http-openapi.json` 实测 |
| 其他 | 64 MiB QSPI NOR、EmulatorSnapshot v1 存档、dump 诊断、Vulkan/CPU SIMD 光学、5 轴 IBIS 等（重资产，不借，见第 8 节）。 | `USER_MANUAL.md:260-307`；`README.md:60-62` |

### 4.2 HTTP API 概要（`docs/api/HTTP_API.md`）

- 绑定 `127.0.0.1` loopback；默认 `httpPort: 8787` 来自 `configurations/jvm/emulator.yaml:3`（`HTTP_API.md:20-24`）。`httpPort:0` 可取临时端口。
- 实测 `docs/api/http-openapi.json`：`openapi: 3.1.0`、`paths=27`、操作数（get/post/put/patch/delete）= **39**；`HTTP_API.md:63` 的 `Complete Endpoint Reference (39 Endpoints)` 与之一致。
- 覆盖面：Core & Catalog 4；Profiler 3；Touch/Buttons/Dials/Viewfinder 11（含 `/api/adc` 的 `modeDial`、`rearDialDetents`、`rearDialPosition`、`rearDialStep`、`ch7/11Override`；`/api/focus-mode`；`/api/shooting-mode`）；Optics & Filter 6（`/api/lens`、`/api/filters`、`/api/nd`）；Audio/Wireless/Telemetry/UI/Theme/NOR 13（含 `/api/audio`、`/api/wireless`、`/api/lang` 6 语言、`/api/theme` 4 机身 + 5 UI、`/api/flash`）；另有 `/api/openapi.json` / `/api/docs` 2 个自描述路由。
- 用途（`HTTP_API.md:5`）：检查实时硬件遥测、自动化物理控制/touch/dials、热插拔镜头/滤镜/主题、驱动 headless 回归脚本。

### 4.3 “可调”边界

GFX 的“宽”主要是**外设/仿真与展示维度**宽（主题、镜头、滤镜、3D 场景、音频、SD、Vulkan、HTTP）。它没有把曝光、白平衡、胶片模拟做成 host 参数面板；这些走未修改固件的菜单，host 只提供物理输入和仿真场景。若 K-3 II 的对比表按“曝光/白平衡/胶片模拟设置项数量”打分，不要把 GFX 的 README 营销段当成主机设置项——手册 `USER_MANUAL.md:11` 已主动划清 scope。

---

## 5. 测试 / 验证完成度

### 5.1 全量静态计数

- `DT/` 下 **123 个 `.kt` 测试文件**（加上 `java/.../audio/NativeAudioBridgeTest.java` 共 124 个测试文件）。
- 静态 `@Test`：`.kt` 531 处；Java 3 处；合计 **534**。123 个 `.kt` 中 114 个含 `@Test`；7 个包分层见 1.2 节。
- 文件名含 E2e/E2E 的 `.kt`：**32** 个；E2E 全依赖 staged release/firmware 的用 `assumeTrue` 可能被跳过（例子见 5.2）。
- 注意：**没有运行**任何 `gradlew test`；`@Test` 数量是静态注解计数，不等于执行数、更不等于通过数。

### 5.2 与 dial / controls 直接相关的测试文件（8 个，共 78 个 `@Test`）

| 测试文件（`DT/` 下） | `@Test` | 摘要（源码级） |
|---|---:|---|
| `FrontDialAndBodyControlsE2eTest.kt` | 1 | 需 staged release / 固件（`assumeTrue` 204-209 行）；断言 v6 profile 启动（219-224）；真机固件 E2E：A 模式前拨轮 CW/CCW 改变主 LCD + 肩屏光圈（251-282），`frontDialPress` 使 HUD F→ISO（284-290），P 模式验证 ISO（292-322）；`fn4` → Performance Boost（324-330）；`focusStickPress` 进 `scr=0x011e`（332-345）；末尾断言 0 设备/发现 fallback、0 flash refusal（347-355）。 |
| `StudioButtonPanelTest.kt` | 9 | JavaFX 非 headless（`assumeFalse` 630 行）。主用例 `modeDialRearDialRotationAndAdcButtonsDispatchCalibratedSettings`（628 起）：`soc-adc.modeDial=A` 与 `rearDialDetents=5` 同步（670-684）；顶拨盘点击 A→M、快捷框 C1（686-695）；后拨轮快捷 CW/CCW 与滚轮得 6/5/4（697-710）；ADC 按钮 4.05M tick 校准保持（724-769）；`rear-focus-selector` 点击/拖动改 `soc-gpio.focusMode`（1322-1334）；`STILL/MOVIE` 横拖（1336-1346）；前/后拨轮拖动产生 detent 且不误触 press、短按 pulse `frontDialPress`（1348-1390）；侧面 knurled wheel 拖动（1392-1405）；pending guard 不被旧快照回弹（1407-1422）；`hasselblad-x2d2` body 主题键位（1427-1450）。 |
| `StudioInputStateTest.kt` | 19 | 输入拥有权/多源、pulse 不误松另一源（12-19 行）、失焦/方向释放与显式 power/debug latch（20-29）、提交失败与重试（30-62）、`releaseAll` 重试（41-53）、单步 hold 的 4.05M tick 校准与 wall ceiling（143-310）、方向互斥/对角（236-309）、重新按压与键盘自动重复（375-443）、coalescing、per-button lock（640-718）等。纯状态机测试为主。 |
| `input/InputBindingsTest.kt` | 25 | 默认键盘空、默认手柄映射完全（38-65）、key spec 解析/编码（69-81）、YAML 往返/兼容（83-151）、rebind/clear/reset 与 displaced action（153-191）、精确 modifier、自动重复不触发（193-209）、text field 抑制（217-227）、两段 RT 序列/滞回/阈值（239-283）、热拔/禁用释放（285-306）、死区滞回（307-320）、拨轮 step 自动重复 fake clock（321-340）、capture 峰值（341-388）、**everyActionHasARoute（389-405）**、lens stepper（406-422）。 |
| `input/InputBindingsDialogTest.kt` | 2 | 对话框每个 `CameraInputAction.entries` 的 kb/gp 行与清除按钮（64 行）；捕获、清除、重置、locale 跟随（50-192）；`runtimeRoutesBoundKeysAndGamepadIntoCameraStudio`（193-258）验证绑定输入经 controller 进 CameraStudio；需 JavaFX。 |
| `input/GamepadPollerTest.kt` | 12 | 帧量化/只报变化、slot 跟随与断连、轮询异常降级、60Hz 后台、pin slot/按名字重连跟随、选择解析、native 缺失优雅退化等（232 行）。 |
| `InputPipelineResponsivenessTest.kt` | 2 | `zeroQueueInputPipelineMenuSequenceAndNoStalePressesDeterministic`：真实 OwnerLoop + UI 队列下按序提交、无 stale press；`benchmarkLiveMenuNavigationAndDebounceCalibration`（438 行）。 |
| `panels/StudioShutterTest.kt` | 8 | 75 ms/4.05M tick 校准下的两段快门状态机：快速点击等 S1/S2 applied + 相机接受、双次点击、长按保留独立半按、取消/时钟回退、无投影仍传真实触点、读out期间忙等（172 行）。 |

> 说明：这里只列“名字/包路径直接指向 dial/controls”的 8 个代表文件；`e2e/` 下还有更多跨功能 E2E。@Test 数来自静态注解计数（`StudioButtonPanelTest` 的 9 包括被分行写的 `@Test`）。以上总和 1+9+19+25+12+2+2+8 = **78**。

### 5.3 验证完成度判断（不过度解读）

- 对“拨轮/按键从 UI 到固件”的覆盖最完整的是 `FrontDialAndBodyControlsE2eTest.kt`：把 `frontDialDetents` 驱动到固件 HUD 像素、press 目标切换、fn4、focusStickPress 一次串起来，但开场 `assumeTrue` 需 staged release + 有效 flash 镜像；缺条件即跳过，不能把文件存在等同于已通过。
- UI 手势（滚轮/拖动/中心点击/焦点拨杆/STILL-MOVIE/pending guard）主要由 `StudioButtonPanelTest` 的 JavaFX 用例覆盖（非 headless）；核心状态机由 `StudioInputStateTest` 等纯测试覆盖；输入绑定数据与路由由 `InputBindingsTest` / `InputBindingsDialogTest` 覆盖。
- 本次仅静态普查，没有 Gradle 测试报告可引用；报告中的“测试数”均不能视为通过数。

---

## 6. 文档 vs 源码：本次实测发现的差异 / 注意点

| 项 | 文档 | 实测源码 | 判断 |
|---|---|---|---|
| 可绑定 actions | `USER_MANUAL.md:142` 写 “35 actions”（根 README 无此句） | `InputBindings.kt:28-69`：**36** 个；`InputBindingsDialog.kt:296-319` 对 `CameraInputAction.entries` 全量建行；`InputBindingsDialogTest.kt:64` 遍历全部 entries | **不一致，差 1**；以 36 为准。当前快照无历史，无法从文档的 35 反推被漏的是哪一个，不脑补。 |
| 内置 3D 场景 | `README.md:62` / `README.zh-CN.md:62` 写 “5 个”（列 5 个，漏 `bokeh-city`）；`USER_MANUAL.md:217-221` 列 6 个 | `SourceSelectorPane.kt:224-273` `PRESET_CHIPS_3D` 共 **6** 个 chip（含 `scene://bokeh-city`） | **README 的 5 已落后**；以实测 preset 列表 6 为准。`CHANGELOG` 还提 `resolution-chart`，但 preset 表没有，不计。 |
| 模式转盘 `-36°/detent` | `USER_MANUAL.md:121` 把 `-36°` 写在拖动交互里 | 拖动触发阈值为 `MODE_DIAL_DRAG_DEG = 22.0`（`CameraStudio.kt:3422`），另有 16 px fallback；`catalog.json:1107-1118` 的视觉 `angleMap` 以 36° 为槽距（P 0、S 36、…、C6 −36） | 数值分别属于“拖动阈值 22°”与“视觉转角 36°”；读手册时不要把 36° 当拖动灵敏度。 |
| 快门 `650 ms` 脉冲 | `USER_MANUAL.md:125`、`CHANGELOG-v0.3.0.md:73` 写 `650 ms` | `desktop/src/main` 检索 `650` 只命中无关 SVG；`StudioShutter.kt:4-13,119-143,183-189` 是用 `4.05M tick`、`13.5M tick` 等 guest tick 状态机推进接触 | 静态源码**没有字面 `650` 常量**可引用；本报告没有实际量测其 wall-clock。引用时用“源码状态机 + tick 校准”而非“650 常量”。 |
| `rearDialStep` | `HTTP_API.md:101` / OpenAPI 列为 `POST /api/adc` 参数 | `AdcFactory.kt:30-48` 的 Setting 无此项；只有 `runtime/ControlServer.kt:735-744` 的相对别名，实际改写 `rearDialDetents` | 不是矛盾：它是 **API 层相对步进别名**，不是 `soc-adc` 组件设置。 |
| `origin` body 主题 | 文档说 4 个内置 body 主题 | `themes/body/` 只有 3 个 pack 目录；`BodyTheme.kt:281-317` 用 `originTheme` + 3 pack 组成 4 | 以代码为准等于 4；别只数 `themes/body/*` 目录误得 3。 |

其余抽查数字（4 body themes / 5 UI themes / 6 languages / 12 lenses / 12 filter slots / 4 gamepads）与源码、README、手册一致。`README.md:60-62` 与 `README.zh-CN.md:60-62` 这两段同源。

---

## 7. 复核命令速查（PowerShell，均只读）

~~~powershell
$T = 'F:\gfx100s-emulator\gfx100s-emulator-main'
# 版本与 changelog
Select-String -LiteralPath "$T\build.gradle.kts" -Pattern 'version = "0.3.0"'        # line 17
Get-Content -LiteralPath "$T\docs\CHANGELOG-v0.3.0.md" -TotalCount 1               # v0.3.0 (2026-11-26)
# 枚举/常量（直接 grep）
Select-String -LiteralPath "$T\desktop\src\main\kotlin\com\github\nyabanban\fuji\emulator\desktop\input\InputBindings.kt" -Pattern 'enum class CameraInputAction|enum class GamepadInput|FRONT_DIAL_CW|defaultGamepadBindings|MAX_SLOTS'
Select-String -LiteralPath "$T\desktop\src\main\kotlin\com\github\nyabanban\fuji\emulator\desktop\panels\ShootingControlsPane.kt" -Pattern 'MODE_DIAL_SLOTS|FOCUS_MODES'
# 拨轮实现位置
Select-String -LiteralPath "$T\components\soc-gpio\src\main\kotlin\com\github\nyabanban\fuji\emulator\components\gpio\GpioFactory.kt" -Pattern 'frontDialDetents|FRONT_DIAL_|frontDialPress'
Select-String -LiteralPath "$T\components\soc-adc\src\main\kotlin\com\github\nyabanban\fuji\emulator\components\adc\AdcFactory.kt" -Pattern 'rearDial|REAR_DIAL|modeDial'
# 文档 35 与 F8 的原文行
Get-Content -LiteralPath "$T\docs\manual\USER_MANUAL.md" | Select-Object -Index (115..152)   # 0-based → 第 116..153 行
# HTTP API OpenAPI 实测
$j = Get-Content -LiteralPath "$T\docs\api\http-openapi.json" -Raw | ConvertFrom-Json
$j.openapi; $j.paths.PSObject.Properties.Name.Count
# 测试静态计数（逐文件 ReadAllLines + 正则 @Test）
$tf = Get-ChildItem -LiteralPath "$T\desktop\src\test" -Recurse -File -Filter *.kt
($tf | ForEach-Object { [regex]::Matches((Get-Content -LiteralPath $_.FullName -Raw), '@Test\b').Count } | Measure-Object -Sum).Sum  # 531
~~~

---

## 8. 对 K-3 II v23 的借鉴 / 不借鉴

> **总原则**：只借 **控件交互模式与信息架构**——独立前后拨轮、滚轮 / 水平拖动 / 中心点按、目标可指派、模式 / 拨轮编程、状态显示。GFX 的 Vulkan 光学、镜头库、音频、六面机身主题等重资产一律不借、不照搬其规模。

### 8.1 可以借（控件 IA）

1. **独立前后拨轮控件，共用一套 detent 抽象**：GFX 前拨轮用 `frontDialDetents`（`GpioFactory.kt:60-61`）、后拨轮用 `rearDialDetents`（`AdcFactory.kt:42-43`），各自是独立累计计数（±10000、±1 一步），各有独立 readback。K-3 II 可做两个独立控件/槽位，各自保存 detent 值、上下限与目标；不要合成一个“调参数”滑条。
2. **三合一手势**：悬停滚轮（`CameraStudio.kt:2541-2554`）→ ±1；水平拖动（`2676-2703`，6 px 起拖、14 px 一步）→ ±1；未拖动短按（`2749-2758`）→ 中心 press / 目标切换。拖动必须吃掉 press（`StudioButtonPanelTest.kt:1348-1368` 测了“拖 36 px 出 2 步但不触发 `frontDialPress`”），K-3 II 也应把“拖而不按”作为硬契约。
3. **目标可指派 / 输入绑定表**：GFX 的 `Controls — Key & Gamepad Bindings` 把 `CameraInputAction`（36 条，按 5 类分组）每行动态列“键盘 / 手柄 / 清除”，按设备捕获、冲突位移、可恢复默认、YAML 持久化（`InputBindings.kt:214-277`；`InputBindingsDialog.kt:296-319`）。K-3 II 可借“**动作表 → 每行动作可指派键/手柄 → 冲突提示 → 重置**”的界面与数据模型，只保留 K-3 II 实际动作。若要做到“拨轮目标可指派”，可像 GFX 的 `frontDialPress` 切换 F→ISO（固件消费）那样，让 K-3 II 宿主显式维护 target 状态。
4. **模式 / 拨轮编程：单源状态 + 队列 + pending 保护**：模式盘同时响应滚轮、旋转拖、右键直达菜单、Controls 面板（`2201-2283`），任何入口最终都落到 `soc-adc.modeDial` 一个状态源；步进用累计 detent / 有界值并排队（`2089-2144`）；新值在途时旧 snapshot 不得回弹 UI（`StudioButtonPanelTest.kt:1407-1422`）。K-3 II 可沿用“多个入口 → 一个状态机 → 回读”的信息架构，以及“以离散步长编程，不直接写最终曝光值”的交互。
5. **状态显示**：`ShootingControlsState.summaryBadge()`（`ShootingControlsPane.kt:28-35`）把 `STILL/MOVIE · 模式 · 对焦` 合成 badge；独立 label 显示拨轮累计（`readback-rear-dial-detents`，测试 710 行）；按 `HOLD/STEP` 区分“按住保持/点按一步”。K-3 II 应显式展示：当前模式、目标、前/后拨轮累计值或当前目标值、pending 状态、是否被锁。
6. **HOLD / STEP 与校准窗口**：`InputActionKind` 只有 20-21 行的两种语义；STEP 自动重复 ✓；单击最少保持 `4,050,000 virtual ticks = 75 ms`，wall 安全上限 `3,000 ms`（`SingleStepButtonHold.kt:20-68`）。K-3 II 可借“按住=持续、点按=一步、超时安全释放”的规则与可配置校准，不必照搬其精确 tick。
7. **内置功能键与用户绑定分离**：F6/F7/F8 是固定功能键（`CameraStudio.kt:2286-2309` 对应 F6 眼感、F7 VIEW MODE、F8 EVF 窗），自定义键盘默认空（`InputBindings.kt:301-302`）；这样不会因默认绑定导致输入框误触。K-3 II 同样可保留自己的固定快捷键 + 空默认用户绑定。
8. **手柄默认档（可裁剪）**：GFX 的“默认即可用 + 全量可重绑 + 死区/两段扳机阈值可调 + 最多 4 槽”是成熟 IA（`InputBindings.kt:197,286-329`）；K-3 II 若只有 1 个手柄，可只借“默认档 + 阈值暴露 + 可重绑”的思想，不要复制 4 槽与 26 个 `GamepadInput` 枚举。

### 8.2 不借 / 不照搬

- **Vulkan 1.1 光学 / GPU compute / 3D 景深场景 / 畸形焦外 / 镜头像差模型**：与 K-3 II 的控件长程计划无关，是重资产（Vulkan 管线、原生 SIMD、3D 资产、Scene preset）。**不借**。
- **12 支镜头库 + `lenses/*.jar` 插件 + LENSCOM/光圈/对焦马达模拟**：不借镜头库与光学参数面；K-3 II 不需要照做 12 个 profile、adapter 组合和 `lens`/`optical-filter` 插件体系。
- **滤镜栈与滤镜插件**：GFX 的 12 槽、6 种元素、Vulkan .spv、Bokeh mask、UV 物理模型等不借；若 K-3 II 要滤镜，也只需独立轻量控件，不要套用 GFX 的完整光学链路。
- **音频引擎**（WASAPI/PipeWire/PulseAudio、5 输入源、3D 场景空间音频）、**六面机身主题**（4 body themes、5 UI themes 的完整主题系统，SVG/PNG 纹理/布局引擎）与**全部 4 个机身主题实现**：不借。最多借“主题是可切换 data-driven 外观”这个抽象；具体 6 面 body 主题、UI CSS 体系都不借。
- **4 手柄 / 26 输入 / 36 动作 / 39 端点 HTTP API 的“全量矩阵”**：不作为 K-3 II 的交付目标；借其 IA，不借其规模。
- **“让固件消费输入”的整套外设仿真路线**：GFX 的 `soc-gpio`/`soc-adc` Gray quadrature + 4.05M tick 校准 + guest firmware UI 反馈，是因其模拟对象是原厂 GFX100S 固件才成立。K-3 II 是宿主演示，**不要**为了让前后拨轮“像 GFX”而引入固件消费模型；让宿主自己的状态字段与显示承担回读即可。
- **GFX 文档自身也有滞后**（35 vs 36、5 vs 6 场景、−36° 拖动、650 ms 常量）：参考时以本文的源码实测数字为准，不把手册数字抄进 K-3 II 的规格。

### 8.3 v23 最小落点（只从上述借鉴里取用）

1. 独立前 / 后拨轮控件各一：滚轮 ±1、水平拖动每 14 px ±1、未拖动的中心点按 = “切换目标/按下”事件；累计 detent 有界 + 读回显示。
2. 一张可指派输入表：动作列表 → 每行动作的键盘/手柄绑定行 → 冲突提示/清除/重置（做 K-3 II 需要的动作子集，不铺满 36 个）。
3. 单一模式/拨轮状态源 + pending guard；滚轮/拖动/右键菜单等入口全部写同一状态，旧快照不回弹。
4. 状态显示：模式、对焦、前后拨轮累计或目标值、是否 pending/locked；HOLD vs STEP 的交互语义明确。

---

*本文所有文件与行号均基于 2026-12-19 的 `F:\gfx100s-emulator\gfx100s-emulator-main` 快照的只读检查；未执行模拟器或测试套件。*
