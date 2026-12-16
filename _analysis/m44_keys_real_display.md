# m44：按键正名（固件开关名 × 官方手册）与「真机显示」对照（2026-12-16 17:5x）

> 触发：用户提出「除了这个界面外能够还原真机显示；以及根据分析或实际操作得到按键的正确名称」。
> 本报告 = 可复核的分析结论 + 首步落地（界面标签 / 机身映射正名 + 测试）；「真机显示」给出差距与路线。
> 参考来源（本机保存在 `_analysis/refs/`，**不入 git**）：
> - **Pentax K-3 II 官方使用手册（英文，120 页）**：<https://www.ricoh-imaging.co.jp/english/support/man-pdf/k-3-2.pdf>
>   （从官方手册索引 <https://www.ricoh-imaging.co.jp/english/support/download_manual.html> 的 K-3II 项取得；
>   2026-12-16 17:3x 经本地代理 127.0.0.1:7897 下载，9,624,449 B；文本 `_analysis/refs/k-3-2.txt`；
>   页码渲染 `_analysis/refs/pages/p10..p21.png`）；下称「手册 PDF pN」= PDF 页序（印刷页 pN-2）。
> - 固件侧证据：`_analysis/d_keysemantics.md`（2026-12-04，开关表/名字表）、`_analysis/refs` 之外无新增固件改动。
> - 本机重核（只读镜像）：开关表 0x020BE3F0 的 (byte,mask)；名字串 DISP/MENU/SWS/SWR 在镜像里。

## 0. 一句话

六个界面键里 **5 个有固件自己的名字**：`S1`=**SWS**（快门半按）、`S2`=**SWR**（快门全按）、`AF`=**AF**（AF 按钮）、
`KEY8F`=**DISP**、`KEY90`=**MENU**；只有 `KEY91`（开关 ID 0x21）在固件开关测试里**没有打印名字**、仍不能定名（不编）。
已把界面按钮改为显示这些名字、修正机身映射中没依据的 5 条；「真机显示」则给出官方手册的显示体系与当前差距（宿主排版仍是硬边界，见 §5）。

---

## 1. 按键正名：6 个界面键 ↔ 固件开关 ↔ 真机

| 界面内部键名（不变） | GPIO 资源 / 状态位 | 固件开关 ID | 固件名（CSwitchTestMode） | 真机上的键（K-3 II 手册 p.8–9；PDF p10–11） | 界面新标签 |
|---|---|---|---|---|---|
| `AF` | 0xA0 → byte5.bit0 | 0x1C | **AF** | **AF button (I)**：AF 按钮（按住对焦，等价半按快门） | `AF` |
| `S1` | 0x42 → byte5.bit4 | 0x1E | **SWS** | **Shutter release button** 半按（第一段） | `S1 半按` |
| `S2` | 0xA1 → byte5.bit1 | 0x1D | **SWR** | **Shutter release button** 全按（第二段，拍摄） | `S2 全按` |
| `KEY8F` | 0x8F → byte5.bit5 | 0x1F | **DISP** | 显示/信息切换键（固件名 DISP；手册有 INFO button (G)「Changes the style of the display on the monitor」——**推断是同一个键，未实机核实**） | `DISP` |
| `KEY90` | 0x90 → byte5.bit6 | 0x20 | **MENU** | **MENU button (F)**：菜单 | `MENU` |
| `KEY91` | 0x91 → byte5.bit7 | 0x21 | **（无名字）** | **未定**（CSwitchTestMode 未打印 0x21 的名字；可能是 Playback 等但**无证据，不编**） | `KEY91` |

### 1.1 证据链（可复核）

1. **开关表 0x020BE3F0**（`_analysis/p0_image.bin`，基址 0x02000000；50 项 × 8 字节 `{u32 byte, u32 mask}`，id 0x00–0x31）：
   本机逐项读得：0x1C=(5,0x01)、0x1D=(5,0x02)、0x1E=(5,0x10)、0x1F=(5,0x20)、0x20=(5,0x40)、0x21=(5,0x80)。
2. **CSwitchTestMode 的 ID→名字**（`d_keysemantics.md` §3，40 个 id；名字串在 0x0285F030–0x0285FD40）：
   0x1C=AF、0x1D=SWR、0x1E=SWS、0x1F=DISP、0x20=MENU；**0x21 不在打印表里**（§5「未知」第 6 条）。
3. **GPIO 资源 → 状态位**（`d_keysemantics.md` §2.2–2.3；`k3ii/host/keypad.py` 的 `KEYS` + `BIT_*`）：
   0xA0→bit0、0xA1→bit1、0x42→bit4、0x8F→bit5、0x90→bit6、0x91→bit7。
4. **手册**：K-3 II「Names and Functions of the Working Parts / Operating Controls」（PDF p10–11）：
   Shutter release button（半按/全按两段）、AF button (I)、MENU button (F)、INFO button (G)、Playback button (3)、
   AE Metering/Delete button (2/L)、OK button (E)、Four-way controller (ABCD) 等 26 个操作件。

⇒ 旧界面标签里 `KEY8F/KEY90/KEY91` 只是**资源 id**；`DISP/MENU` 是固件自己的名字，可以正名（已改）。

---

## 2. 24 位矩阵键 + 其它直连开关的固件名（补充；来源 d_keysemantics §2–§3）

| 组/位（设备） | 开关 ID | 固件名 | 真机含义（手册对照，**推断**标注） |
|---|---|---|---|
| 0 / 0 | 0x00 | 4WOK | OK button（四向键中央） |
| 0 / 1–4 | 0x01–0x04 | 4WL / 4WR / 4WU / 4WD | 四向键 左/右/上/下（左右上下按手册图示：4WU 上、4WD 下） |
| 0 / 5 | 0x05 | INFO | INFO button (G)（**与 0x8F 的 DISP 是两个不同开关**；哪个是机背 INFO 未定） |
| 0 / 6 | — | （未用） | — |
| 0 / 7 | 0x06 | LIVE | Live View/REC button (d) |
| 1 / 0 | 0x07 | AFAREA-S | Change AF Point/Card slot switch button (n)【推断】 |
| 1 / 1 | 0x08 | SMD【推断】 | Capture mode selector switch (still/movie) (l)【推断】 |
| 1 / 2 | 0x09 | AFMD【推断】 | Focus mode switch (c)【推断】 |
| 1 / 4 | 0x0A | RAW | RAW/Fx button (a) |
| 1 / 5 | 0x0B | AFMD-S | AF Mode button (b)【推断】 |
| 2 / 0–3 | 0x0C | MODE（4 位编码） | Mode dial (9)：4-bit 编码，不是 4 个独立键 |
| 2 / 4 | 0x0D | ERASE（测试也打 AEMD） | AE Metering/Delete button (e) 的播放删除面 |
| 2 / 7 | 0x0E | GPS | GPS button (7) |

其它具名（非本机 6 键；ID 名字来自同一开关测试）：0x11 ISO、0x12 XVAVSET（EV 补偿?）、0x13 AEL（AE Lock (j)）、
0x16 PRV（预览/主开关?）、0x19 MIC、0x1A HED（耳机）、0x1B GREEN（Green (k)）、0x29 DOOR（卡仓门）、
0x2C/0x2D FDL/RDL（前/后拨轮）、0x2F/0x30 SD1/SD2。**未命名**：0x21（0x91 直读键）等。

---

## 3. 本轮代码改动（首步落地）

1. **`k3ii/ui/keylabels.py`（新）**：`SWITCH_IDS`、`FIRMWARE_NAMES`、`KEY_LABELS`（内部键名不变，只换显示标签）。
2. **`k3ii/ui/app.py`**：`_draw_keys` 画按钮时用 `KEY_LABELS.get(name, name)` → 界面显示 `AF / S1 半按 / S2 全按 / DISP / MENU / KEY91`。
3. **`k3ii/ui/keymap.py` 更正**：旧表 5 条无依据映射（back.ok→KEY91、back.menu→KEY8F、back.play→KEY90、back.info→S1、back.delete→S2）——
   其中 `KEY8F` 固件名是 **DISP** 不是 MENU；S1/S2 是快门半按/全按不是 INFO/删除。新表只保留有依据的：
   `back.menu→KEY90`（MENU）、`back.af→AF`（AF）、`front.release→S1`（半按）。
   其余（back.ok/info/delete/play/dpad）→ 不映射并写原因（OK=4WOK、INFO=0x05、DEL=ERASE 都是矩阵位，不在 6 个直读键里；回放键无已证实对应）。
4. **`k3ii/host/keypad.py`** 注释更新（0x8F→DISP、0x90→MENU、0x91→0x21 无名）；内部键名未改（避免破坏调用与既有测试）。
5. **测试**：新增 `tests/test_ui_keylabels.py`（5 条：标签、固件名/开关 ID、回镜像核 0x020BE3F0 表、app 接线、机身映射）；`tests/test_ui_keymap.py` 的 describe 用例改为用 back.menu。
   已跑：`pytest tests/test_ui_keylabels.py tests/test_ui_keymap.py tests/test_ui_fwmenu.py tests/test_ui_input.py tests/test_keypad.py` → **102 passed**（3.71 s）。

---

## 4. 「真机显示」：官方手册的显示体系 vs 当前界面

### 4.1 手册里真机的显示（K-3 II；PDF p12–p21）

| 显示 | 进入 | 内容（手册字段数） | 手册页 |
|---|---|---|---|
| **Status Screen（待机状态屏）** | 拍摄待机（取景器拍摄） | 26 项：曝光模式/AE Lock/数码滤镜/无线 LAN/GPS/防抖/电池/电子转盘/快门/光圈/EV/EV 条/感光度/AE 测光/对焦方式/卡槽/文件格式/可拍张数/闪光曝光补偿/白平衡微调/驱动模式/白平衡/对焦区域/自定义影像/闪光模式/操作指引 | PDF p12–p13 |
| **Control Panel（控制面板）** | 待机按 INFO | 28 项：功能名/设置/卡槽/可拍张数/ISO AUTO/高光校正/阴影校正/数码滤镜/像素位移/文件格式/JPEG 质量/记录像素/HDR/驱动/闪光/对焦区域/对焦/峰值/存储卡选项/曝光补偿/记录音量/播放音量/帧率/日期时间/目标位置 … | PDF p14 |
| **Live View（实时取景）** | 按 Live View/REC | 26 项叠加：曝光模式/闪光/驱动/白平衡/自定义影像/数码滤镜/无线 LAN/GPS/AE 测光/防抖/电池/温度警告/电子水平仪/HISTOGRAM/EV 补偿/EV 条/操作指引/AE Lock/快门/光圈/感光度/文件格式/卡槽/可拍张数/Movie SR/对焦框… | PDF p13 |
| **Playback Mode（回放）** | 按 Playback | 单张/多张/文件夹/日期/旋转/放大…（p.66–69） | PDF p16+ |
| **菜单（MENU）** | 按 MENU | 菜单页/标签（A1… 等）；按 INFO 显示帮助 | PDF p21+ |
| **Shooting Info Display selection screen** | 状态屏上按 INFO 循环 | 状态屏/控制面板/直方图等切换 | PDF p12 |

手册示例数值只是示意：Status screen 例 P / 1/4000 / F5.6 / ISO 12800 / ±0 EV；Control panel 例 ISO AUTO 100–3200。

### 4.2 当前模拟器的实际（诚实对照）

- 现在 `--camera` 的背屏 = `FirmwareMenuSource`：**像素**用固件 `draw_string` 画、**文案**是固件文本库原文（63+ 条目录回读），
  但**排版（24px 格、行距）、层级（两级演示）、选中项、触发**都是宿主的 → 不是真机的 Status Screen/Control Panel/菜单。
- 不带 `--camera` 的默认屏幕源 = 固件驱动链上传的一帧，实测 8192×256 条纹测试图（不是 UI）。
- **固件自己的 UI 在可达稳态里没有被调度**（60,000,000 条 0 命中 14 个界面站点；服务层 116 槽空；见 v13/v16/v17 §2.2）——
  所以「直接跑出真机界面」目前做不到。

### 4.3 可选路线（需选一个方向；我建议 A 先做）

- **A. 手册复刻的状态屏（宿主排版，明确标注）**：按手册 p12 的 26 项字段与状态屏版式做一页 `--realscreen`（或替换 `--fwtext` 页），
  用固件字库/固件文本库能拿到的部分（如 P 模式、ISO 等演示值要明确标「示意」），标「按官方手册版式示意（宿主排版）」。
  ——这是可以马上做的，但**仍不是固件 UI**；值来自演示/宿主状态，不是真机拍摄参数。
- **B. 直调固件 UI 函数（研究）**：从 258 个 draw_string 调用点里找状态屏/菜单函数，走「直调协议」+ 造 UI 状态去调；
  风险高、可能大；若成功才是「固件自己画出的真机界面」。目前**没有**已找到的入口。
- **C. 参考图对照**：把手册 p12–p14 的状态屏/控制面板/Live View 示意（已抽到 `_analysis/refs/pages/`）做成对照页；不改模拟器输出。
- 另：**键名/真机按键表**已按 §1 正名；若你能在真机上按一下对照（尤其 0x91/0x21 对应哪个键、DISP 是否就是 INFO），可以把 §1 的两个「推断/未定」钉死。

---

## 5. 未知 / 下一步

1. **0x91 → 开关 ID 0x21 的名字**：固件 CSwitchTestMode 没打印；本轮未找到其它名字来源（K-1 II / K-3 III 固件字符串簇里也无直接对应）。**仍未知**。
2. **DISP 是否就是机背 INFO 键**：固件名 DISP 对应 GPIO 0x8F；手册 INFO (G) 是「改变显示样式」；同时矩阵里另有 INFO(0x05)。未实机验证 → 标推断。
3. 「真机显示」路线 A/B/C 需要用户选方向；本报告未改任何屏幕渲染（只改键名标签与机身映射）。
4. 参考 PDF/页图 9.6 MB 存 `_analysis/refs/`（已加 .gitignore，不入库）；来源 URL 可随时重下。

---

## 6. 更正块（m46，2026-12-16 20:3x–20:5x）

- §1 的按键正名（AF / SWS / SWR / DISP / MENU；KEY91=0x21 未定）不变，仍是当前口径。
- §2 的 24 位矩阵键名（4WOK/4WL/4WR/4WU/4WD…）在 m46 被接入 `--camera/--fwmenu` 菜单导航：4WU 上 / 4WD 下 / 4WOK 进入 / MENU 返回上级（`_analysis/m46_matrix_menu_keys.md`）；旧「KEY90 上移 / KEY91 下移 / S1 进入 / S2 返回」已删。
- §5 未知项经 m47 只读探针复核：0x91/0x21 仍无名字、DISP↔INFO 仍不能定（新增只是否证/调用图，见 `_analysis/m47_key_unknown_probe.md`）。

---

## 7. 追记（m47–m56，2026-12-16 晚–12-17 凌晨）：§4.1 的显示体系表已过时

- **页码口径**：§4.1 的「PDF pXX」是 PDF 页序；印刷页 = PDF − 2。m48 起一律双标：Status = 印刷 p.10（PDF p.12）；Control Panel = 印刷 p.12（PDF p.14）；Live View = 印刷 p.11（PDF p.13）；selection = 印刷 p.13（PDF p.15）。
- **Shooting Info Display selection 不是「状态屏上按 INFO 循环」一屏 6 项**（m47 §2.1/§4.1）：手册 印刷 p.13 表分两组——取景器 4 项（Status Screen / Electronic Level / Display Off / Electronic Compass）与 Live View 2 项（Standard Information Display / No Information Display）；进入是**控制面板显示时按 G(INFO)**，C/D 选、E 确认。
- **字段表以 m47/m48 为准**：Control Panel 28 项为手册原文（含 High-ISO NR / Slow Shutter Speed NR / Distortion Correction / Peripheral Illumination Correction / AF Assist Light / AA Filter Simulator 等）；Status 26 项、Live View 26 项见 `m48_routea_corrections.md` / `m47_routea_manual_next.md` / `m48_manual_tables_verify.md`。
- **已落地（m48–m56）**：`--realscreen` 四屏宿主近似复刻（Status / Control Panel 字段索引格 / selection 仅显示 / Live View 占位+HUD；DISP 三态 + LIVE 宿主演示键）；仍是宿主 PIL 示意、手册示例值、非固件像素。见 `README.md` §0.5.2、`m56_review_fixes.md`。
- 本报告 §4.1 表原文保留为 12-16 傍晚时点的旧读法（未改旧文）；§4.3 路线 A 已在 m45–m50 实现。
