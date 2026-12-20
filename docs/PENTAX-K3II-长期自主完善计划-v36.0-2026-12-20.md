# PENTAX K-3 II 固件模拟器 · 长程自主完善计划 v36.0（2026-12-20 设计稿 · 未执行）

> **状态：仅记录，尚未执行。** 基线：`477f42c`（v35.0 Post-RC 最终收据）、collect **684**、tracked 4128、工作树 clean（2026-12-20 17:32 本机核对）。
> 触发：用户 2026-12-20 17:31「当前项目还有哪些不足，设计一份长程自主执行完善的任务目标，但是先不执行」。
> 相关：[当前入口 v35.0](PENTAX-K3II-当前入口-v35.0-2026-12-20.md)、[收口 v35.0](PENTAX-K3II-收口-v35.0-2026-12-20.md)、[最终验收 v35.0](PENTAX-K3II-最终验收-v35.0-2026-12-20.md)、[发布前清单 v35.0](PENTAX-K3II-发布前清单-v35.0-2026-12-20.md)、[文档索引 v35.0](PENTAX-K3II-文档索引-v35.0-2026-12-20.md)、`_analysis/m117`–`m123`。

## 0. v35.0 收口后的现状（基线）

一句话：**宿主演示为主的 K-3 II 固件模拟器工作区；v35.0 把「宿主演示菜单/响应式/便携/长稳/工程化」推进到本地 RC 证据齐备的状态，684 tests，未发布；固件自然调度仍未解锁（Phase A 负结果、已止损），UI 全部宿主绘制/示例值。**

| 项 | v35.0 终值（2026-12-20 09:30 前后） |
|---|---|
| HEAD / 分支 / tracked | `477f42c` / master / **4128** 文件（clean） |
| 测试 | collect **684**；源 `def test_` **670**；22 UI focused **181**；C4 5 + D 6；+session 198 |
| 全量 gate | 代码/门禁 `7f5f9a2`：**684 passed, 0 skipped, 1 warning in 358.26s**；四项 388.5s；AV 149 行；exit0 @04:56:35 |
| 无字体 | 204 passed, 5 skipped in 21.63s（`9f40621`） |
| 最终 full CI（`477f42c`） | **PASS 512.9s**；9 步 rc0（doc_guard/consistency/doc_audit/pytest_full 355.35/verify_all 18.67/verify_lv 10.05/verify_evening 112.11/selfcheck 3.69/demo_fast 10.60） |
| 最终 clean-clone（`477f42c`） | zip **10,940,031 B**；tracked 4128 / initial 4130；collect 684（1.76s）/ selfcheck 2.9s / focused 192（21.7s）/ fast_gate 29.5s（四项 29.4s）/ demo 10.6s，全 exit0 |
| `release_check --strict`（clean `477f42c`） | READY（evidence only, not released）；blockers=[] warnings=[]；doc_guard 12 文件 0 命中 |
| 便携 artifact（本地 ignored） | `_analysis/refs/portable_v35/PENTAX-K3II-v35.0-portable.zip` **43,053,315 B / SHA-256 `491efc72…382ac1b` / 1,887 entries**；plan 1,883/130,609,951B；manifest 后 1,887/130,636,958B；解包+投毒 PYTHONPATH+`-sE` info/selfcheck 全过 |
| 长稳 | 30/90/300/900/1800/3600s origin、600/3600s forest、120/1800s compact125（sim1366×728）全 PASS；1h origin 720/720 auto；1h forest 720/720；WS 约 193–198MiB（峰 198.48）、Private 峰 168.77MiB；句柄/GDI 平台 |
| 复核 | reviewer-v35-e Addendum-2（`9f40621`）：**0 Blocker / 0 剩余 Major；M1、M2 闭环**；之前 v35-c4/d 同类闭环 |
| 已知负结果 | Phase A E1/E2/E3 全负、E4-lite 只读读表仍阴；C3 真实系统输入两轮均**未验**（未绕过） |
| 发布状态 | **未发布**、未上传、未签名、无 tag、无 remote；公开发布 NO-GO（发布前清单未勾选项） |

v35.0 已交付（摘要）：Phase B 宿主演示 Menu P2（5 类 14 页签、91 顶层 + 60 组内行、可切页/只读子页/Playback 返回恢复）；C1 viewport/`--ui-info`；C2 响应式主窗/compact 滚动/`--ui-scale`/安全面板布局；C4 便携目录+zip 与 soak；A 只读时间盒（负）；D 工程化（doc_guard / collect_receipts / ci_local / release_check / CHANGELOG / 发布前清单 / 索引）；Post-D/Post-RC 加固与多小时 soak。详见 v35 入口与收口。

## 1. 当前不足（2026-12-20 17:56 再次核对：collect 684 / 0.32s；doc_guard 12 文件 0 命中）

按「影响 × 可行动性」排序。**已归因/已止损的项不再列为缺陷**（见 1.4）。

### 1.1 P0 · 真实性与可复现性硬缺口（影响：所有对外结论的置信度）

| ID | 不足 | 现状证据（v35 收据） | 可完善方向 |
|---|---|---|---|
| **G1** | **真实系统输入从未验** | C3 两轮未验：m112 `FOREGROUND_DENIED`；m121 `activate` 后只读 Win32 实测探针已到前台（TkTopLevel hwnd 6686986 / pid 4108），截图正常，但 `pwin.click([612,465])` 窗口定向点击 dispatched 后 **无 `handle_key` 记录**；一次 `useSystemInput:true` 等待审批 30s 超时未执行。所有「可操作」证据来自 Tk `event_generate`、`_on_key_click` 直调、隐藏 smoke —— **都不是 OS 级鼠标/键盘** | Phase E 阶梯：E2a 窗口定向键盘（未试过，记非 OS 级）→ E2b 经批准 `useSystemInput:true` → E2c 用户手动跑 `tools/real_input_probe.py`；只有 OS 级真通过才升级口径 |
| **G2** | **真实 DPI / 多显示器未验** | 本机 2560×1392 / 100% 单屏；`--sim-workarea 1366x728 --ui-scale 1.25` 是**模拟**；未在真实 Windows 125%/150% 系统缩放、多屏、负坐标屏验证；compact125 的 1h soak 只是模拟工作区 | Phase E/H 只读 DPI 探测（GetDpiForWindow / screen enumeration）；可做「真实 125% 系统缩放下 120s smoke」作为可选；做不到就保持「未验」 |
| **G3** | **便携边界未验 + 不可复现** | zip 43,053,315B / SHA `491efc72…` / 1,887 entries 在本机解包+投毒 PYTHONPATH+`-sE` 通过；但未在**无 Python 干净机**、非 Windows、ARM、**双击 bat** 验证；zip 两次构建 SHA 不同；**unicorn 许可证文本缺口**；无 SBOM、无签名 | Phase H：`--deterministic` 两次同 SHA + SHA256SUMS + SBOM + unicorn BSD 全文 + 最小干净环境验证（并如实写「不是干净机」若做不到）；不发布 |
| **G4** | **长稳只覆盖 `--auto`，无性能基线** | 30/90/300/900/1800/3600s origin、600/3600s forest、120/1800s compact125 全 PASS；但 soak 不驱动真实交互；跨轮绝对基线不同（WS 起 193.05 / 197.00 / 192.86MiB）只能看同轮趋势；**无启动→首帧、自动步间隔、按键延迟**的基线数字 | Phase F5 `tools/perf_probe.py` 三次中位 JSON 入库；Phase H 用 `--auto` + 视口/主题矩阵补 1 轮短 soak；不把跨轮基线直接合并 |
| **G5** | **CI 分层没覆盖高风险门禁；无覆盖率基线** | `ci_local --layer full` 9 步 PASS 516.3s，但**不含**无字体测试、clean-clone、`release_check --strict`、便携解包验证、soak；`coverage` 已安装但无基线；部分验收证据是本地 ignored 日志，clean clone 不能直接重放；无 OS 级 E2E | Phase F6：新增 `--layer release`（或扩 full）串起 nofont / clean-clone / release_check strict / 便携 verify / 短 soak；coverage 子集基线；`tools/doc_links.py` 检查本地链接 |

### 1.2 P1 · 功能深度（影响：用户可直接感知的完整度）

| ID | 不足 | 现状证据 | 可完善方向 |
|---|---|---|---|
| **G6** | **Menu P3 未做：绝大多数菜单行只读** | 5 类 14 页签 91 顶层 + 60 组内行已建；**只有 Image Capture Settings 的 3 个 HostParams（format / jpeg_pixels / jpeg_quality）可编辑**（HostParams 全库 16 项，仅 3 项接入菜单）；其余只读 detail；**Playback 菜单（手册 p.16+）未做**；根页值与 detail 值可不一致（A1 HDR 根 `HDR AUTO` vs detail `Off`）；长句/图标用 ASCII 占位；条件项 `Exposure Mode` 总显示 | Phase G：从 m106 渲染页选 3–5 组纯枚举/开关类（候选：HDR Capture 3、Lens Correction 4、LCD Display 3、D-Range Settings 2、File No. 2、Electronic Level 2）接入 HostParams；统一口径；Playback 有依据才做；≥3 组 ≥10 行可编辑 |
| **G7** | **键盘可达性为零** | 全 UI 无 `<Tab>` / `takefocus` / `focus_set` / 方向键焦点遍历（grep 无命中）；只有 9 项宿主快捷键 + 按键条（依赖鼠标点）；无 Q/R 映射；无长按重复 / E-Dial 语义；无对比度/无障碍自评 | Phase F：Tab/Shift+Tab 焦点环（可见焦点，默认像素 hash 不变）+ Enter/Space 激活；Tk 层键盘旅程测试；Q/R 只做手册有依据的；5 主题对比度纯计算；如实称「无障碍-lite」 |
| **G8** | **界面是宿主近似（性质，不在主攻）** | 宿主 PIL 480×320 画布，图标/长句/默认值是手册示例或 HostParams 演示；**不是固件像素、不是真机菜单树、不是实时设置**；受 Phase A 全负限制 | 不做；继续在 caption/legend/文档醒目标注；不得把宿主演示写成「已实现真机 UI」 |

### 1.3 P2 · 工程与文档

| ID | 不足 | 现状证据 | 可完善方向 |
|---|---|---|---|
| **G9** | **文档体量大、可维护性差** | 入口 45,485B / 收口 31,947B / 自主推进 25,339B / 最终验收 19,435B；README 98,338B；多份 v35 并存；`doc_guard` 仅覆盖 12 文件；无链接检查；大量数字靠手工维护 | Phase F：新增 v36 一页现状（短）+ 入口指针；`tools/doc_links.py` 本地 Markdown 相对链接检查；数字用 `collect_receipts` 抽；不改历史快照 |
| **G10** | **发布资产完整性未做** | 无 `SHA256SUMS`、无 SBOM、unicorn 许可全文缺、zip 不可复现、无签名；发布前清单 NO-GO 未勾选项仍在 | Phase H：见 G3/H1–H5；`release_check --strict` 扩到 SBOM/校验/基线，仍**不发布** |
| **G11** | **仓库根残留 12 个 `c2probe_*` 目录** | 2026-12-20 05:06 / 08:33 生成（ignored；其中 2 个各 1 文件 23,209B，其余空）；`.pytest_cache/`、`pytest-of-*` 等也在根 | 小清理项：查明来源（C2 探针/测试临时目录）后删除或改用 `tmp_path`；不计分，不占阶段 |

### 1.4 已归因 / 已止损，不再当作待修缺陷

- **AV 149 噪声**：unicorn 2.1.4 Windows TCG lazy-commit first-chance AV（1GB MEM_RESERVE，VEH 0x110a0 提交 4MB）；两行最小复现；`check_all.py -o addopts=` 重开 faulthandler 才打印；**不是缺陷**（m74）。
- **Phase A 固件自然链路**：E1/E2/E3 全负；E4-lite 只读读表仍阴（P-cold 读 4,355 / 写 1,256，仅 4 个真登记槽；P-resume +10M 读 0 写 0）；只读边界下不可解锁、**已止损**（m114 / m120）。除非出现新证据或用户点名，不再投入。
- **C3 未验不是「已实现」**：口径保持「未验」，不绕过、不伪造；v36 Phase E 是唯一正攻方向（需用户批准系统输入或手动交接）。

### 1.5 不足 → 阶段映射（一眼看）

| 不足 | G1 | G2 | G3 | G4 | G5 | G6 | G7 | G8 | G9 | G10 | G11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 阶段 | E | E/H | H | F/H | F | G | F | — | F | H | 小清理 |

## 2. 长程任务总目标（v36.0）

> 在 `477f42c` 基线上、**不发布、不改固件/镜像/检查点/引擎/默认像素**，用 4–8 个自主轮次（≤10 小时）完成：**E 真实输入闭环（有结论即可）→ F 键盘可达性 + 质量基线 → G Menu P3 可编辑扩展 → H 发布准备 v2（仍不发布）**。每阶段以可复现证据收口（新测试、focused、无字体、全量 gate、clean-clone、独立 reviewer；数字来自日志），旧默认像素 hash 不变，宿主演示标注不变。做不到的如实写「未验」。

### 2.1 预期终态（v36.0 完成时应同时成立）

1. **G1 有可判定终态**：OS 级真实鼠标/键盘走通至少 `MENU → 4WD → 4WOK → 4WR 改值 → 4WOK → MENU`（截图 + `handle_key` 记录）；或经批准/用户交接仍不能通过时如实记为「未验（原因…）」。**不接受「未验当作通过」，不允许绕过**。
2. **键盘可达**：Tab/Shift+Tab 可见焦点环，键盘可完成「MENU 开 → 选行 → 进子菜单 → 改 JPEG pixels → 确认 → 退出」；Tk 层旅程测试通过；无焦点时默认像素 hash 与 v35 相同。
3. **Menu P3**：≥3 组、≥10 行新可编辑（宿主演示），逐条标注手册页码来源；根/detail 值口径有说明；旧 hash 不变；新联系人表截图。
4. **质量基线**：`tools/perf_probe.py` 的首帧/步间隔/按键延迟 JSON；coverage 子集基线；`doc_links` 0 断链；`ci_local --layer release` 一键可跑（无字体 + clean-clone + release_check strict + 便携 verify + 短 soak）。
5. **发布准备 v2**：可复现 zip（或如实说明残差）；`SHA256SUMS` 全覆盖；SBOM；unicorn 许可全文；最小干净环境（或写明「非干净机」）；`release_check` 涵盖新项。
6. **工程纪律**：collect 684 → 约 710–740；gate 0 failed；clean-clone 全过；reviewer-v36 0 Blocker / 0 Major；`doc_guard` 0 命中；文档数字与日志一致。
7. **边界不变**：未发布 / 未上传 / 未签名 / 无 tag / 无 remote；固件、镜像、检查点、引擎、默认像素未改；不把宿主演示称为真机 UI。

### 2.2 不做 / 延后

- **G8 界面近似**：性质问题，不主攻；继续诚实标注。
- **G11 目录残留**：顺手小清理，不占阶段。
- **Phase I**：条件触发（新证据 / 用户点名），否则不启动。
- 公开 release：无用户明确批准永不进入。

## 3. 分阶段计划

### Phase E（P0 · 1 轮）真实输入闭环（C3 收尾）

**目的**：把「真实系统输入未验」从悬而未决变成有判定结论的收口（通过，或如实未验）；确认「虚拟按键条 → Tk → HostParams → 画面重绘」在真实 OS 输入下成立，或指出断点。

**E1 探针增强（`tools/real_input_probe.py`）**
- 新增 `--snapshot-out <path>`：起步/结束窗几何、当前 screen page、HostParams 值 JSON；`--start-page menu` 直接进菜单；`--seconds` + watchdog 保持。
- 日志每步记 dispatched、`handle_key` 记录、画面 hash / page。

**E2 三级阶梯（每级失败即记录并停，不绕过）**
- **E2a 窗口定向键盘（未试过）**：对探针 Tk 窗用 `pwin.pressKey` / `sendKeyEvent`（窗口定向，非 OS 级）。记录 dispatched 与是否收到 `handle_key` / 画面变化；**不得**标成 OS 级证据。
- **E2b OS 级系统输入**：`useSystemInput:true` 需用户批准（上一轮 30s 审批超时未执行）。批准后：点击前 `GetForegroundWindow` 读回 + 截图 → MENU → 4WD → 4WOK → 4WR → 4WOK → MENU，每步日志。若再超时 → 写清「等待审批超时，未执行」并停。
- **E2c 用户手动**：请用户跑 `tools/real_input_probe.py --seconds 120`（或直接手动点）并回传日志；用户没做就维持未验。

**E3 若 E2b/E2c 有真实输入**：核对 HostParams 值变化（例如 jpeg_pixels 24M→14M）、画面重绘、退出后状态；截图证据（`docs/images/` 或 ignored + 索引）并标注本机/该路径。
**E4 文档**：新 m125+ 报告；入口/收口/验收/README/CHANGELOG 若改口径须全节一致；旧 m112/m121 保留原状（时点快照）。

**DoD**：报告有明确「OS 级通过 / 未验（原因）」结论与逐项证据；无伪造、无残留窗口；若通过，可重复一次。
**边界**：仅改 `tools/real_input_probe.py` + 文档；不改产品行为；不脚本 SendInput；不重放已拒绝的同一调用（须新观察）。

### Phase F（P1 · 1–2 轮）键盘可达性 + 质量/文档基线

**F1 焦点遍历（核心）**：`realscreen` 虚拟键条/菜单行建立 Tab 顺序（`<Tab>` / `<Shift-Tab>`）；`<Return>` / `<space>` 激活；可见焦点环（canvas 2px 外框或高亮）+ 焦点提示；**无焦点时与 v35 默认像素逐字节一致**；compact 滚动宿主也支持。当前 grep 显示 `takefocus` / `focus_set` / `<Tab>` 无命中，需新增绑定（`app.py` 等处）。
**F2 键盘旅程测试（Tk 层）**：`event_generate('<KeyPress>')` 走通 MENU → 4WD → 4WOK → 4WR 改值 → 4WOK 确认 → MENU 退出；断言焦点顺序、改值、页面；明确「Tk 层，不是 OS 级」。
**F3 键位语义**：Q/R 只在手册有依据时才映射（读 p.19–20 / 按键表）；长按重复可选；`--help` 与帮助文本列出新增键。
**F4 无障碍-lite**：对 5 个内置主题做前景/背景对比度计算（WCAG 相对亮度公式），出表；不达标的标注；不称 WCAG 认证。
**F5 性能基线**：新 `tools/perf_probe.py`：启动到首帧、`--auto` 步间隔 100 次、按键→重绘延迟；3 次取中位；JSON 入库（`_analysis/` 或 docs 数据）。
**F6 质量门**：`ci_local` 加 `--layer release`（或扩 full）：nofont → clean-clone → release_check --strict → 便携 verify → 120s soak；`tools/doc_links.py` 本地相对链接检查 0 断链；coverage 子集基线（如 `k3ii/ui/hostmenu.py` + `hostparams.py` + `realscreen.py`；pytest-cov 已安装）。
**F7 文档**：如起 v36 版入口，保持一页现状（短）+ 索引指向；数字用 `collect_receipts` 抽取。

**DoD**：Tab 旅程测试通过；旧默认像素 hash 不变（列 hash 清单 + 单测）；perf/coverage JSON；doc_links 0；`ci_local --layer release` 实跑 PASS。
**风险**：焦点改动可能触碰 pixel hash → 无焦点默认不变 + 显式 hash 单测兜底。

### Phase G（P1 · 1–2 轮）Menu P3 可编辑扩展

**G1 选组**（从 m106 渲染页 / 手册 PDF p.22–28 取，纯枚举/开关类优先）：候选 HDR Capture（3）、Lens Correction（4）、LCD Display（3）、D-Range Settings（2）、File No.（2）、Electronic Level（2）、Digital Preview（4）、Slideshow（4）。**先做 3 组即可**：HDR Capture、Lens Correction、LCD Display。
**G2 HostParams 扩展**：按 `hostparams.py` 的 `PARAM_GROUPS` / `PARAM_SPECS` 增加新字段（保留旧 16 项不动）；菜单 root 显示当前值；子菜单 4WL/4WR 步进、4WOK 确认、MENU 取消；caption/legend 标 `host demo menu P3 · editable host value`。
**G3 口径统一**：detail 只读页与 root 显示一致，或在页内标 `manual default` 与宿主值区分；A1 条件项 `Exposure Mode` 注明手册 *1。
**G4 Playback 菜单（可选）**：仅在手册 p.16+ 有足够依据时做一处；否则不做并记录。
**G5 回归**：旧菜单其余页 hash 不变（除新可编辑页）；新测试 ≥4；新联系人表截图 `docs/images/k3ii-v36-menu-*.png`。

**DoD**：≥3 组、≥10 行可编辑；新测试通过；旧 hash 不变；逐条手册来源；独立复核。
**边界**：全部宿主演示，不是固件状态、不是实时相机设置。

### Phase H（P2 · 1–2 轮）发布准备 v2（仍不发布）

**H1 可复现 zip**：`build_portable.py --deterministic`（固定时间戳/排序；`SOURCE_DATE_EPOCH` 或重打包）；连跑两次比 SHA-256；做不到就记录差异来源并写「不可复现（原因）」，不硬凑。
**H2 资产完整性**：`SHA256SUMS` 全文件；SBOM（CPython 3.13.12、Pillow 12.1.1、unicorn 2.1.4、Tcl/Tk、内置 DLL 等）；unicorn 许可证 BSD 全文 + attribution 补进 `NOTICES`；`release_check` 检查存在。
**H3 最小干净环境**：PATH 仅 System32、清 PYTHONPATH/PYTHONHOME、临时 USERPROFILE/APPDATA、`-sE -B`；`run_portable.bat` 无参数启动 → UI 起 → 关窗；若无法用 Windows Sandbox / VM 验证 → 如实写「非干净机」。
**H4 真实 DPI 只读探测**：`GetDpiForWindow` / `tk scaling` 读回；如会话支持真实 125% 系统缩放 → 120s smoke；否则记录读数（100%）并留「未验」。
**H5 `release_check --strict` 扩展**：SBOM / 校验和 / 基线 / 新文档；配合 `--layer release` 跑一次。
**H6 v36 收据**：新报告（m125+）、四文档、CHANGELOG 增量、索引；`release_check` READY（evidence only, not released）。

**DoD**：上述产物存在并可复跑；`release_check --strict` 仍 READY（blockers=[]）；**仍不发布、不签名、不打 tag**。

### Phase I（P3 · 条件触发，≤1 轮）

仅在出现**新证据**（新表 / 读者线索 / 用户点名）时，做 E4 的完整静态读者映射；否则**不启动**。不重开 Phase A 全量评估（已止损，m114/m120）。

## 4. 执行约束

- **基线**：HEAD `477f42c`、collect 684（源 def 670）、tracked 4128、clean（本设计稿入库后如多一个 docs commit，以新 HEAD 为执行基线并记录）。
- **不发布**：不上传、不签名、无 tag、无 remote；不调用发布/网络动作；公开 release 需用户明确批准。
- **不改**：固件、镜像、检查点、引擎、已结案逆向基线、v35 默认像素 hash；不改历史收据（m112/m121 等时点快照）。
- **不伪造**：宿主演示必须标 `host demo`；未验就写「未验」；系统输入必须经用户批准，不脚本 `SendInput`、不绕过 CUA 拒绝、不把 window-directed 当 OS 级。
- **每阶段证据包**：新 `_analysis/m125+_*.md` 报告 → focused → 无字体 → 全量 gate → clean-clone → 独立 reviewer-v36 → findings 闭环 → 四文档（入口/收口/验收/推进）与 README/CHANGELOG/索引同步；数字只填实测，用 `collect_receipts` 抽。
- **时间盒 / 止损**：每阶段有上限；连续 3 次同一阻塞无进展 → 停止该阶段，写「未达成 + 原因」，转下一阶段；用户随时可打断或改优先级。
- **环境**：本机 Windows；pytest 需 `PYTHONPATH=..._analysis/sandbox_shim`、`TEMP/TMP` 指向可写临时目录、`PYTHONUTF8=1`；用仓库 `tools/` 现成入口；不安装网络依赖。
- **测试计数**：新测试加入后 collect 必须上升并可解释（`--collect-only -q`）；若不变要写明理由。

## 5. 建议顺序与时间盒

| 顺序 | 阶段 | 建议投入 | 依赖 | 价值/理由 |
|---|---|---|---|---|
| 1 | **E** 真实输入闭环 | 0.5–1 轮 | 用户批准或用户手动（E2b/E2c） | 把最悬的 C3 结掉；无批准也能走 E2a/E1 留档 |
| 2 | **F** 键盘可达性 + 质量基线 | 1–2 轮 | 无 | 用户可感知、可测，直接回应 G7/G4/G5/G9 |
| 3 | **G** Menu P3 | 1–2 轮 | 无 | 直接回应「菜单只读」的主要功能缺口 G6 |
| 4 | **H** 发布准备 v2 | 1–2 轮 | 建议在 F/G 后 | 资产完整性 G3/G10；仍不发布 |
| 5 | I（可选） | ≤1 轮 | 新证据 | 没证据不启动 |

**默认时间盒**：用户回复「按 v36.0 自主推进」且未给 deadline 时，按上表顺序，**上限 4–8 轮或 6–10 小时**；到 6 小时若仍在进行，评估是否收尾；到上限或用户 deadline 立即收口（写清已完成/未完成）。

## 6. 验收总则（DoD）

1. 每个 Phase 的 DoD 逐条打勾，有实测数字与日志；未达成的写成「未达成（原因）」，不降级为已实现。
2. 全量 gate：0 failed；collect 与源 `def test_` 数字一致；新测试点能解释；旧默认像素 hash 回归通过。
3. clean-clone（zip 解包到新目录）通过；`doc_guard` 0 命中；`consistency_check` / `doc_audit` 一致；`release_check --strict` READY。
4. 独立 reviewer-v36：0 Blocker / 0 剩余 Major（Major 必须闭环，Minor 记录）。
5. 文档与日志数字一致；历史 v35 收据未被改写；边界声明齐全。
6. 终止条件：全部 DoD 达成，或时间盒/用户 deadline 到 — 无论哪种，写最终收口并停止。

## 7. 风险与应对

| 风险 | 概率 | 影响 | 应对 |
|---|---|---|---|
| E2b 系统输入仍要不到审批/再次超时 | 高 | E 无法升级为 OS 级 | E2c 用户手动；做不到就如实「未验」，不绕过 |
| Tab 焦点改动触碰默认像素 hash | 中 | 回归 | 无焦点时默认渲染逐字节不变 + 显式 hash 单测 |
| 手册依据不足 / PDF 文本层错列 | 中 | Menu P3 选组错 | 只用渲染页（m106 已证），逐条页码；优先纯枚举组 |
| 可复现 zip 做不到完全一致 | 中 | H1 不达标 | 记录差异来源；允许如实写「不可复现（原因）」，不硬凑 |
| 无法用干净机 / Sandbox | 高 | 干净环境验证不完整 | 最小环境验证 + 如实「非干净机」；不冒称干净机通过 |
| 时间盒不够 / 阶段延展 | 中 | 收口不完整 | 每阶段独立收口；上限即停；下轮可续 |
| 文档数字漂移 / 占位残留 | 中 | doc_guard fail | `collect_receipts` 抽数 + `doc_guard` + 复核 |
| reviewer 新 Blocker/Major | 中 | 返工 | 修复或记录；0 Major 才收 |
| 测试环境权限 / 临时目录残留 | 低 | 偶发失败 | 用 `tmp_path`；清理 `c2probe_*` |

## 8. 授权方式（尚未执行）

- **本文件只是设计稿**：未创建 goal、未改任何产品代码/测试、未执行任何 Phase；仓库只多一份计划文档（+ 索引指针）。
- 用户可回复：
  - 「**按 v36.0 自主推进**」→ 从 Phase E 开始，按 §5 顺序 + 默认时间盒（建议同时给 deadline，如「到 08:30」）。
  - 「**开始 Phase E**」/「先 F」/「只做 G + H」→ 指定范围。
  - 「**批准系统输入**」→ 仅授权 E2b 的 `useSystemInput:true` 探针。
  - 「不做了，只保留计划」→ 到此为止。
- 可选 goal 文本（参考，用户在回复里用方括号替换）：

```text
在 477f42c 基线上按 docs/PENTAX-K3II-长期自主完善计划-v36.0-2026-12-20.md 自主推进 Phase E → F → G → H；不发布、不改固件/引擎/默认像素；系统输入需先取得用户批准，未验不冒充通过；到 [deadline] 或 6–10 小时上限收口，产出收口/验收/复核并停止。
```

## 9. 附录

### 9.1 基线复现命令（本机）

- collect：`python -m pytest --collect-only -q -o addopts= -p no:cacheprovider`（在 `pentax/` 下；需 `PYTHONPATH=_analysis/sandbox_shim`、可写 TEMP、`PYTHONUTF8=1`）→ 本次核对 **684** / 0.32s。
- `python tools/doc_guard.py` → 12 文件 0 命中（本次核对）。
- `python tools/ci_local.py --layer docs|fast|full|release`（release 为 v36 新增的候选）。
- `python tools/release_check.py --strict --portable-zip _analysis/refs/portable_v35/PENTAX-K3II-v35.0-portable.zip`。
- `python run_ui.py --realscreen --auto --float-monitor --body-window --controls-window`；`python run_ui.py --ui-info`。

### 9.2 证据索引（v35 基线）

- 入口/收口/验收/推进：`docs/PENTAX-K3II-{当前入口,收口,最终验收,自主推进}-v35.0-2026-12-20.md`、`docs/PENTAX-K3II-发布前清单-v35.0-2026-12-20.md`、`docs/PENTAX-K3II-文档索引-v35.0-2026-12-20.md`。
- 报告：`_analysis/m117_post_d_hardening_soak.md` … `m123_forest3600_soak.md`、`m124_clean_clone_v35_final.txt`；复核 `m118_review_v35_e.md`。
- Soak：`_analysis/soak_v35/`（30/90/300/900/1800/3600 origin、forest 600/3600、compact125 120/1800 的 json/csv/log）。
- Phase A：`_analysis/phase_a/`（e1–e4 脚本与输出）；报告 m114、m120。
- 截图：`docs/images/k3ii-v35-*.png`（宿主演示/显式模拟标注）。
- 便携 ignored：`_analysis/refs/portable_v35/PENTAX-K3II-v35.0-portable.zip`（43,053,315B / SHA-256 `491efc72…382ac1b` / 1,887 entries）。

### 9.3 上一版计划

[长期自主完善计划 v35.0](PENTAX-K3II-长期自主完善计划-v35.0-2026-12-19.md)（设计稿，已执行完毕：B/C1/C2/C3/C4/A/D 与 Post-D/Post-RC）。本 v36.0 为其后续；已执行/已归因项见 §1.4。

### 9.4 版本与再核对

- 本文件写于 2026-12-20 18:07 前后（再次核对 HEAD `477f42c`、collect 684、doc_guard 0 命中）；入库（docs-only，+238 行计划 + 索引 1 行）后 tracked **4129**、collect 仍 684、工作树 clean、`release_check --strict` READY。**执行时以当时 HEAD 为准**（基线 477f42c + 本 docs-only 提交）。
- 执行前若 HEAD / collect 改变，以执行时实测为准并在报告中写明；本文件的基线数字是设计时点快照。

