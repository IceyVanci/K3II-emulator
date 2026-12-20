# PENTAX K-3 II 固件模拟器 · 长程自主完善计划 v36.0（2026-12-20 设计稿 v1.2 · 未执行）

> **状态：仅记录，尚未执行。** 基线：`477f42c`（v35.0 Post-RC 最终收据）、collect **684**、tracked 4128、工作树 clean（2026-12-20 17:32 本机核对）；本设计稿 docs-only 入库后 tracked **4129**。
> 审校：**v1.1**（2026-12-20 19:05）——按独立评审更正 5 处事实/口径、补时间盒/定量阈值/版号/许可等缺口，详见 §10。
> 用户验收追加：**v1.2**（2026-12-20 21:45）——用户反馈「menu 中的二级菜单仍然无法进入」；复现判读 + 新增 **G13 / Phase G0**（§11；`_analysis/m125_menu_second_level_feedback.md`）。
> 触发：用户 2026-12-20 17:31「当前项目还有哪些不足，设计一份长程自主执行完善的任务目标，但是先不执行」。
> 相关：[当前入口 v35.0](PENTAX-K3II-当前入口-v35.0-2026-12-20.md)、[收口 v35.0](PENTAX-K3II-收口-v35.0-2026-12-20.md)、[最终验收 v35.0](PENTAX-K3II-最终验收-v35.0-2026-12-20.md)、[发布前清单 v35.0](PENTAX-K3II-发布前清单-v35.0-2026-12-20.md)、[文档索引 v35.0](PENTAX-K3II-文档索引-v35.0-2026-12-20.md)、`_analysis/m117`–`m123`。

## 0. v35.0 收口后的现状（基线）

一句话：**宿主演示为主的 K-3 II 固件模拟器工作区；v35.0 把「宿主演示菜单/响应式/便携/长稳/工程化」推进到本地 RC 证据齐备的状态，684 tests，未发布；固件自然调度仍未解锁（Phase A 负结果、已止损），UI 全部宿主绘制/示例值。**

| 项 | v35.0 终值（2026-12-20 09:30 前后） |
|---|---|
| HEAD / 分支 / tracked | `477f42c` / master / **4128** 文件（clean；设计稿入库后 4129） |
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
| **G6** | **Menu P3 未做：绝大多数菜单行只读** | 5 类 14 页签 91 顶层 + 60 组内行已建；**只有 Image Capture Settings 的 3 个 HostParams（format / jpeg_pixels / jpeg_quality）可编辑**（HostParams 全库 16 项，仅 3 项接入菜单）；其余只读 detail；**B1 Playback 页签 6 顶层行已在；未做的是手册 p.16+ 的回放操作/子页功能**；根页值与 detail 值可不一致（A1 HDR 根 `HDR AUTO` vs detail `Off`）；长句/图标用 ASCII 占位；条件项 `Exposure Mode` 总显示 | Phase G：从 m106 渲染页选 3–5 组纯枚举/开关类（候选：HDR Capture 3、Lens Correction 4、LCD Display 3、D-Range Settings 2、File No. 2、Electronic Level 2）接入 HostParams；统一口径；Playback 有依据才做；≥3 组 ≥10 行可编辑 |
| **G7** | **键盘可达性为零** | 全 UI 无 `<Tab>` / `takefocus` / `focus_set` / 方向键焦点遍历（grep 无命中）；只有 12 项宿主快捷键（F5–F11、`[` `]` `,` `.`、Ctrl+R；`keybindings.py` DEFAULT_ROWS）+ 按键条（依赖鼠标点）；无 Q/R 映射；无长按重复 / E-Dial 语义；无对比度/无障碍自评 | Phase F：Tab/Shift+Tab 焦点环（可见焦点，默认像素 hash 不变）+ Enter/Space 激活；Tk 层键盘旅程测试；Q/R 只做手册有依据的；5 主题对比度纯计算；如实称「无障碍-lite」 |
| **G8** | **界面是宿主近似（性质，不在主攻）** | 宿主 PIL 480×320 画布，图标/长句/默认值是手册示例或 HostParams 演示；**不是固件像素、不是真机菜单树、不是实时设置**；受 Phase A 全负限制 | 不做；继续在 caption/legend/文档醒目标注；不得把宿主演示写成「已实现真机 UI」 |
| **G13** | **菜单二级入口「无法进入」：可发现性/可达性（用户验收实报，2026-12-20 21:34）** | 用户原话「menu中的二级菜单仍然无法进入」。复现（`28650cf`，真 session + Tk Button-1）：**状态机通** — `MENU → 4WD×2 → 4WOK` 进 `image_capture`；A1 HDR Capture / A2 Lens Correction / B1 Slideshow 4WOK 均进 detail；4WR 24M→14M。**但** 91 顶层行仅 **14 行有 ▶**（13 detail + 1 子菜单），77 行 4WOK 只给英文 notice；A1 默认行 Exposure Mode 无 ▶；屏幕行不可点、无键盘 Enter/方向键；hint 写 `4WOK: open` 未说仅 ▶ 行；detail 全只读。旧测试用假 bridge/直调 handle_key，未覆盖真桥 + Tk 点击 E2E（m125） | **Phase G0（P0-反馈）**：先取证用户步骤；修提示/引导（动态 hint、中文 notice、▶ 图例、help 三步）；可选屏幕行点击/Enter=4WOK；自动化 14 ▶/77 非 ▶ + 真实 session Tk E2E；用户复验。**先于 G P3** |

### 1.3 P2 · 工程与文档

| ID | 不足 | 现状证据 | 可完善方向 |
|---|---|---|---|
| **G9** | **文档体量大、可维护性差** | 入口 45,485B / 收口 31,947B / 自主推进 25,339B / 最终验收 19,435B；README 98,338B；多份 v35 并存；`doc_guard` 仅覆盖 12 文件；无链接检查；大量数字靠手工维护 | Phase F：新增 v36 一页现状（短）+ 入口指针；`tools/doc_links.py` 本地 Markdown 相对链接检查；数字用 `collect_receipts` 抽；不改历史快照 |
| **G10** | **发布资产完整性未做** | 无 `SHA256SUMS`、无 SBOM、unicorn 许可全文缺、zip 不可复现、无签名；发布前清单 NO-GO 未勾选项仍在 | Phase H：见 G3/H1–H5；`release_check --strict` 扩到 SBOM/校验/基线，仍**不发布** |
| **G11** | **仓库根残留 12 个 `c2probe_*` 目录** | 2026-12-20 05:06 / 08:33 生成（ignored；其中 2 个各 1 文件 23,209B，其余空）；`.pytest_cache/`、`pytest-of-*` 等也在根 | 小清理项：查明来源（C2 探针/测试临时目录）后删除或改用 `tmp_path`；不计分，不占阶段 |
| **G12** | **项目许可与依赖清单缺口（评审新增）** | 顶层无 `LICENSE`；无 `requirements.txt` / `pyproject.toml`（版本只在解释器 `pip show` 里）；发布前清单只列第三方许可 | Phase H：补最小依赖清单 + 项目 LICENSE（许可选择需用户拍板）；SBOM 复用 |

### 1.4 已归因 / 已止损，不再当作待修缺陷

- **AV 149 噪声**：unicorn 2.1.4 Windows TCG lazy-commit first-chance AV（1GB MEM_RESERVE，VEH 0x110a0 提交 4MB）；两行最小复现；`check_all.py -o addopts=` 重开 faulthandler 才打印；**不是缺陷**（m74）。
- **Phase A 固件自然链路**：E1/E2/E3 全负；E4-lite 只读读表仍阴（P-cold 读 4,355 / 写 1,256，仅 4 个真登记槽；P-resume +10M 读 0 写 0）；只读边界下不可解锁、**已止损**（m114 / m120）。除非出现新证据或用户点名，不再投入。
- **C3 未验不是「已实现」**：口径保持「未验」，不绕过、不伪造；v36 Phase E 是唯一正攻方向（需用户批准系统输入或手动交接）。

### 1.5 不足 → 阶段映射（一眼看）

| 不足 | G1 | G2 | G3 | G4 | G5 | G6 | G7 | G8 | G9 | G10 | G11 | G12 | G13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 阶段 | E | E/H | H | F/H | F | G | F | — | F | H | 小清理 | H | **G0** |

### 1.6 用户验收反馈的诊断（2026-12-20 21:45 · G13 → Phase G0）

- **能进入**（真 session + 真 `InputBridge.tap_matrix` 固件采样 + Tk `event_generate('<Button-1>')`，非假桥）：`KEY90 → 4WD×2 → 4WOK` → layer `image_capture` → `4WD → 4WR` jpeg_pixels 24M→14M → `4WOK` confirm；A1 HDR Capture / A2 Lens Correction / B1 Slideshow 的 `4WOK → detail` 也通过；`--auto` + 三面板同条件复测也通过。
- **缺口更可能在可发现性**：91 顶层行只有 **14 行有 ▶**（13 detail + 1 可调子菜单），**77 行 4WOK 仅英文 notice**；A1 默认高亮第 0 行 `Exposure Mode` 无 ▶；屏幕行不可点；无键盘 Enter/方向键；hint 固定 `4WOK: open`；detail 全只读。
- **待确认**：若用户确按 `4WD×2 → 4WOK` 仍失败，则与本次复现不符 → 要用户步骤/截图，按 bug 处理（G0-a），不预设结论。
- 详细证据：`_analysis/m125_menu_second_level_feedback.md`；计划落点：§3 Phase G0、§11。

## 2. 长程任务总目标（v36.0）

> 在 `477f42c` 基线上、**不发布、不改固件/镜像/检查点/引擎/默认像素**，在默认 **8 小时**时间窗内（约 4–8 个自主回合；授权时可改 deadline）完成：**G0 菜单二级入口可达性（用户验收）→ E 真实输入闭环（有结论即可）→ F 键盘可达性 + 质量基线 → G Menu P3 可编辑扩展 → H 发布准备 v2（仍不发布）**。每阶段以可复现证据收口（新测试、focused、无字体、全量 gate、clean-clone、独立 reviewer；数字来自日志），旧默认像素 hash 不变，宿主演示标注不变。做不到的如实写「未验」。

### 2.1 预期终态（v36.0 完成时应同时成立）

1. **G1 有可判定终态**：OS 级真实鼠标/键盘走通至少 `MENU → 4WD×2 → 4WOK → 4WD → 4WR（24M→14M）→ 4WOK → MENU`（截图 + 每键 `handle_key` 记录）；或经批准/用户交接仍不能通过时如实记为「未验（原因…）」。**不接受「未验当作通过」，不允许绕过**。
2. **键盘可达**：Tab/Shift+Tab 可见焦点环，键盘可完成「MENU 开 → 选行 → 进子菜单 → 改 JPEG pixels → 确认 → 退出」；Tk 层旅程测试通过；无焦点时默认像素 hash 与 v35 相同。
3. **Menu P3**：≥3 组、≥10 行新可编辑（宿主演示），逐条标注手册页码来源；根/detail 值口径有说明；旧 hash 不变；新联系人表截图。
4. **质量基线**：`tools/perf_probe.py` 的首帧/步间隔/按键延迟 JSON；coverage 子集基线；`doc_links` 0 断链；`ci_local --layer release` 一键可跑（无字体 + clean-clone + release_check strict + 便携 verify + 短 soak）。
5. **发布准备 v2**：可复现 zip（达不到则记未达成 + 残差）；`SHA256SUMS` 全覆盖；SBOM + 依赖锁；全量第三方许可；最小干净环境（或写明「非干净机」）；`release_check` 涵盖新项。
6. **工程纪律**：collect 684 → **≥696**（约 700–720；F 约 8–15 / G 约 4–8 / H 约 2–4 新增，以实际为准）；gate 0 failed；clean-clone 全过；reviewer-v36 0 Blocker / 0 Major；`doc_guard` 0 命中；文档数字与日志一致。
7. **边界不变**：未发布 / 未上传 / 未签名 / 无 tag / 无 remote；固件、镜像、检查点、引擎、默认像素未改；不把宿主演示称为真机 UI。
8. **菜单二级入口可达（G13，用户验收）**：hint/notice 明确「▶ = 4WOK 可进入」；14 个 ▶ 行全部可进入、77 个非 ▶ 行有明确提示；真实 session + Tk 点击 E2E 通过；用户复验通过（或报告写明仍失败并给步骤）。
9. **完成判据**：P0（G1–G5）每项都有判定终态（通过，或写明「未验（原因）＋如何再验」），且 F/G/H 必做项达成，才可写「v36.0 完成」；否则只写「本轮收尾 · 部分达成」并逐条列未达成。**未验 ≠ 通过**，P0 不得默默略过。

### 2.2 不做 / 延后

- **G8 界面近似**：性质问题，不主攻；继续诚实标注。
- **G11 目录残留**：顺手小清理，不占阶段。
- **Phase I**：条件触发（新证据 / 用户点名），否则不启动。
- 公开 release：无用户明确批准永不进入。

## 3. 分阶段计划

### Phase G0（P0-反馈 · 上限 0.5 小时）菜单二级入口可达性（用户验收反馈）

> 触发：2026-12-20 21:34 用户反馈「menu中的二级菜单仍然无法进入」。复现判读见 §1.6 / §11 / `_analysis/m125_menu_second_level_feedback.md`。

**G0-a 用户步骤取证（先做）**：请用户确认当时 ①按的是 `4WD×2 → 4WOK` 吗 ②点了屏幕里的行吗 ③按了键盘 Enter/方向键吗；要屏幕提示原文/截图。按用户步骤复现；若按 ① 仍失败 → 记 bug，不预设「可发现性」解释。
**G0-b 提示/引导修复（不改状态机语义）**：
- 选中带 ▶ 行 → hint `4WOK: open <label>`；选中无 ▶ 行 → 中文提示「此行为只读目录项，无子页；带 ▶ 的行可 4WOK 进入（如 Image Capture Settings）」；help 菜单根页加三步：`4WD 选 ▶ 行 → 4WOK 进入 → MENU 返回`。
- legend/符号：明确 `▶ = 4WOK 可进入`；说明 91 行里只有 14 行有 ▶（13 detail + 1 可调）；把 `host demo (P2): ... no host subpage` 的英文冷提示改中文/可见。
**G0-c 可选输入别名**：屏幕行单击 = 选中该行，双击 = 4WOK（与 F1 键盘 Tab/Enter 一起做）；走白名单 + 前后 hash。
**G0-d 自动化**：
- HostMenuModel 遍历：14 个 ▶ 行 `enter()` 均为 detail/submenu，77 个非 ▶ 行均为 notice；断言计数。
- 新增真实 session + 真 `InputBridge` + Tk `event_generate('<Button-1>')` E2E（`tests/test_ui_menu_e2e.py`，缺资产 skip）：`KEY90 → 4WD×2 → 4WOK`（layer=image_capture）→ `4WD → 4WR → 4WOK`（jpeg_pixels 24M→14M）。
- 截图：菜单 root 带 ▶ + submenu + detail；收据进 m125→m126。
**G0-e 回归 & 复验**：旧默认像素 hash 不变（hint/notice 属菜单页白名单）；改文字涉及 golden 的测试同步；用户复验通过或如实「待复验」。

**DoD**：用户能按（或经提示）进入至少一个 ▶ 子页并看到明确反馈；或按用户步骤复现失败 → bug 单列；自动化 14/77 与真实 session E2E 通过。**不改**：不把 detail 说成可编辑；不把「14 行」当全部。

### Phase E（P0 · 上限 1 小时）真实输入闭环（C3 收尾）

**目的**：把「真实系统输入未验」从悬而未决变成有判定结论的收口（通过，或如实未验）；确认「虚拟按键条 → Tk → HostParams → 画面重绘」在真实 OS 输入下成立，或指出断点。

**E1 探针增强（`tools/real_input_probe.py`）**
- 新增 `--snapshot-out <path>`：起步/结束窗几何、当前 screen page、HostParams 值 JSON；`--start-page menu` 直接进菜单；`--seconds` + watchdog 保持。
- 日志每步记 dispatched、`handle_key` 记录、画面 hash / page。

**E2 三级阶梯（每级失败即记录并停，不绕过）**
- **E2a 窗口定向键盘（未试过）**：对探针 Tk 窗用 `pwin.pressKey` / `sendKeyEvent`（窗口定向，非 OS 级）。记录 dispatched 与是否收到 `handle_key` / 画面变化；**不得**标成 OS 级证据。
- **E2b OS 级系统输入**：`useSystemInput:true` 需**用户聊天同意** + **当次 CUA `useSystemInput` 审批通过**（上一轮 30s 审批超时未执行；聊天说「批准」≠ 审批成功）。通过后：点击前 `GetForegroundWindow` 读回 + 截图 → `MENU → 4WD×2 → 4WOK → 4WD → 4WR（24M→14M）→ 4WOK → MENU`（A1 行 2 = Image Capture Settings，子菜单行 1 = JPEG Recorded Pixels）→ 每步日志。若再超时/被拒 → 写清「未执行」并停，不重试同一调用。
- **E2c 用户手动**：请用户跑 `tools/real_input_probe.py --seconds 120`（或直接手动点）并回传 `_analysis/real_input_probe.log`；用户没做就维持未验。

**E3 若 E2b/E2c 有真实输入**：核对 HostParams 值变化（例如 jpeg_pixels 24M→14M）、画面重绘、退出后状态；截图证据（`docs/images/` 或 ignored + 索引）并标注本机/该路径。
**E4 文档**：新 m125+ 报告；入口/收口/验收/README/CHANGELOG 若改口径须全节一致；旧 m112/m121 保留原状（时点快照）。

**DoD / 通过定义**：OS 级通过 = E2b 或 E2c 至少 1 次完整走完上述序列，**每键都有 `handle_key` 记录**、page/layer/`jpeg_pixels` 变化符合期望（24M→14M、退出回原页）、有开始/结束截图，且可重复一次；E2a 另记（窗口定向，非 OS 级）。未达成则写「未验（原因）」。结论必须二选一；无伪造、无残留窗口。
**边界**：仅改 `tools/real_input_probe.py` + 文档；不改产品行为；不脚本 SendInput；不重放已拒绝的同一调用（须新观察）。
**阻塞处理**：E2b 若本轮拿不到用户批准或审批超时，E 以 E2a 结果 + 「未验」收尾，**不等**，继续 F；批准后随时可补 E2b。

### Phase F（P1 · 上限 2 小时）键盘可达性 + 质量/文档基线

**F1 焦点遍历（核心）**：`realscreen` 虚拟键条/菜单行建立 Tab 顺序（`<Tab>` / `<Shift-Tab>`）；`<Return>` / `<space>` 激活；可见焦点环（canvas 2px 外框或高亮）+ 焦点提示；**无焦点时与 v35 默认像素逐字节一致**；compact 滚动宿主也支持。当前 grep 显示 `takefocus` / `focus_set` / `<Tab>` 无命中，需新增绑定（`app.py` 等处）。
**F2 键盘旅程测试（Tk 层）**：`event_generate('<KeyPress>')` 走通同 §2.1-1 的序列 `MENU → 4WD×2 → 4WOK → 4WD → 4WR（24M→14M）→ 4WOK → MENU`；断言焦点顺序、改值、页面；明确「Tk 层，不是 OS 级」。
**F3 键位语义**：Q/R 只在手册有依据时才映射（读 p.19–20 / 按键表）；长按重复可选；`--help` 与帮助文本列出新增键。
**F4 无障碍-lite**：对 5 个内置主题做前景/背景对比度计算（WCAG 相对亮度公式），出表；目标 WCAG 2.1 AA：正文 ≥4.5:1、大字（≥18pt 或 14pt 粗）≥3:1；不达标列例外表；不称 WCAG 认证。
**F5 性能基线**：新 `tools/perf_probe.py`：启动到首帧、`--auto` 步间隔 100 次、按键→重绘延迟；3 次取中位；JSON 入库（`_analysis/` 或 docs 数据）；初版硬上限（三次中位）：启动→首帧 ≤3s、auto 步间隔 ≤100ms、按键→重绘 ≤100ms；超限记「待调查」；复测偏差 >20% 要重测或说明噪声。
**F6 质量门**：`ci_local` 加 `--layer release`（或扩 full）：nofont → clean-clone → release_check --strict → 便携 verify → 120s soak；`tools/doc_links.py` 本地相对链接检查（范围 `docs/*.md` + README + CHANGELOG，排除 `_analysis/`/历史归档；先测当前断链基线，之后 0 新增）；coverage 子集基线（`k3ii/ui/hostmenu.py` + `hostparams.py` + `realscreen.py`；pytest-cov 7.1.0 / coverage 7.13.5 已装；记 statement 覆盖率，后续不得低于基线 −2pp；不要求 100%）；**`doc_guard` 的 v35 glob 扩到 v36 文档**；测试数变化后同步 `release_check` 的 `test_count_docs`（现读 v35 入口 684）与 v36 文档数字。
**F7 文档**：起 v36 版入口/索引（沿用 v35 命名惯例；v35 历史不改），保持一页现状（短）；数字用 `collect_receipts` 抽取。

**DoD**：Tab 旅程测试通过；旧默认像素 hash 不变（列 hash 清单 + 单测）；perf/coverage JSON；doc_links 0；`ci_local --layer release` 实跑 PASS。
**风险**：焦点改动可能触碰 pixel hash → 无焦点默认不变 + 显式 hash 单测兜底。
**范围分级**：F1–F2 必做；F3–F5 尽量；F6/F7 若时间不够可顺延（只记未达成），避免 2 小时过载。

### Phase G（P1 · 上限 2 小时）Menu P3 可编辑扩展

**G-a 选组**（从 m106 渲染页 / 手册 PDF p.22–28 取，纯枚举/开关类优先）：候选 HDR Capture（3）、Lens Correction（4）、LCD Display（3）、D-Range Settings（2）、File No.（2）、Electronic Level（2）、Digital Preview（4）、Slideshow（4）。**先做 3 组即可**：HDR Capture、Lens Correction、LCD Display（3+4+3=10 = 最低线；任一组依据不足就换候补组，不硬做）。
**G-b HostParams 扩展**：按 `hostparams.py` 的 `PARAM_GROUPS` / `PARAM_SPECS` 增加新字段（保留旧 16 项不动）；菜单 root 显示当前值；子菜单 4WL/4WR 步进、4WOK 确认、MENU 取消；caption/legend 标 `host demo menu P3 · editable host value`。
**G-c 口径说明（不改旧默认像素）**：保持双口径（如 A1 HDR 根 `HDR AUTO` vs detail `Off`）并加文字说明 `manual default`；**不**为了「统一」改旧默认值。若改说明文案会动页面像素 → 列白名单并记前后 hash，白名单外 hash 必须不变；A1 `Exposure Mode` 注明手册 *1 同理。
**G-d Playback 菜单（可选）**：仅在手册 p.16+ 有足够依据时做一处；否则不做并记录。
**G-e 回归**：白名单（新可编辑组所在页 + 说明文案页）之外旧菜单页 hash 不变；新测试 ≥4；新联系人表截图 `docs/images/k3ii-v36-menu-*.png`。

**DoD**：≥3 组、≥10 行可编辑；新测试通过；旧 hash 不变；逐条手册来源；独立复核。
**边界**：全部宿主演示，不是固件状态、不是实时相机设置。

### Phase H（P2 · 上限 2 小时）发布准备 v2（仍不发布）

**H1 可复现 zip**：`build_portable.py --deterministic`（固定时间戳/排序；`SOURCE_DATE_EPOCH` 或重打包）；连跑两次比 SHA-256；做不到就记录差异来源，**记为 H1 未达成（不通过）**，不硬凑。
**H2 资产完整性**：`SHA256SUMS` 全文件；SBOM（CPython 3.13.12、Pillow 12.1.1、unicorn 2.1.4、Tcl/Tk、OpenSSL、sqlite 等）；**全量第三方许可**（逐组件 license 文件 + 来源 + hash；现 NOTICES 多为 metadata 级；unicorn BSD 全文补齐）；加 **G12**：依赖锁（精确版本 + sha256 + Python/平台指纹；SBOM 不是锁）、最小 `requirements.txt`、项目 LICENSE 决策（需用户拍板）；`release_check` 对缺项直接 fail。
**H3 最小干净环境**：PATH 仅 System32、清 PYTHONPATH/PYTHONHOME、临时 USERPROFILE/APPDATA、`-sE -B`；`run_portable.bat` 无参数启动 → UI 起 → 关窗；若无法用 Windows Sandbox / VM 验证 → 如实写「非干净机」→ **H3 未达成**（部分验证只作参考）。
**H4 真实 DPI 只读探测**：`GetDpiForWindow` / `tk scaling` 读回；如会话支持真实 125% 系统缩放 → 120s smoke；否则记录读数（100%）并留「未验」（不阻断 H 完成）。
**H5 `release_check --strict` 扩展**：SBOM / 校验和 / 基线 / 新文档；**同步 v36 硬编码**：version 期望 36.0.0、`REQUIRED_DOCS` 加 v36 文档、`check_doc_counts` 改读 v36 入口/README、`doc_guard` glob 含 v36；配合 `--layer release` 跑一次。
**H6 v36 收据**：新报告（m125+）、四文档、CHANGELOG 增量、索引；**版本同步 `VERSION`=`36.0.0`、`k3ii.__version__`、`CHANGELOG [36.0.0]`（未发布）**（如不升版须写明保持 35.0.0）；`release_check` READY（evidence only, not released）。

**DoD**：上述产物存在并可复跑；`release_check --strict` 仍 READY（blockers=[]）；**仍不发布、不签名、不打 tag**。任何未达成项单列；有未达成项时 H 只记「部分达成」，不得称 H 通过。

### Phase I（P3 · 条件触发，上限 1 小时）

仅在出现**新证据**（新表 / 读者线索 / 用户点名）时，做 E4 的完整静态读者映射；否则**不启动**。不重开 Phase A 全量评估（已止损，m114/m120）。

## 4. 执行约束

- **基线**：`477f42c` + 本计划 docs-only 提交（tracked 4129）、collect 684（源 def 670）、clean（2026-12-20 18:06 实测）；执行时以当时 HEAD/实测为准并记录。
- **不发布**：不上传、不签名、无 tag、无 remote；不调用发布/网络动作；公开 release 需用户明确批准。
- **不改**：固件、镜像、检查点、引擎、已结案逆向基线、v35 默认像素 hash；不改历史收据（m112/m121 等时点快照）。
- **不伪造**：宿主演示必须标 `host demo`；未验就写「未验」；系统输入必须经用户批准，不脚本 `SendInput`、不绕过 CUA 拒绝、不把 window-directed 当 OS 级。
- **每阶段证据包**：新 `_analysis/m125+_*.md` 报告 → focused → 无字体 → 全量 gate → clean-clone → 独立 reviewer-v36 → findings 闭环 → 四文档（入口/收口/验收/推进）与 README/CHANGELOG/索引同步；数字只填实测，用 `collect_receipts` 抽。
- **时间盒 / 止损**：每阶段有硬上限（§5 表）；同一阻塞连续 3 次尝试（每次有新的观察/证据）无进展 → 停止该阶段，写「未达成 + 原因」，转下一阶段；用户随时可打断或改优先级。
- **独立复核**：reviewer-v36 = 不参与实现的独立评审（subagent），审本轮 diff / 证据 / 口径；每阶段末 + 收口各一次，复审 ≤2 轮。Blocker = 事实错报 / 越界 / 伪造 / 旧 hash 回归；Major = 关键 DoD 漏洞或未解释回归；0 Blocker / 0 剩余 Major 才收，Minor 记录。
- **提交**：每阶段独立 commit（主题写清阶段与证据号），可单独 revert；不改写历史收据。
- **环境**：本机 Windows；pytest 需 `PYTHONPATH=..._analysis/sandbox_shim`、`TEMP/TMP` 指向可写临时目录、`PYTHONUTF8=1`；用仓库 `tools/` 现成入口；不安装网络依赖。裸 `python` 若是 WindowsApps stub → 用 `py -3.13` 或绝对路径 Python 3.13。
- **测试计数**：新测试加入后 collect 必须上升并可解释（`--collect-only -q`）；若不变要写明理由。
- **用户验收反馈优先**：新的用户验收反馈先做 triage（m125 报告，复现/判读/是否 bug）；影响主线的 P0 反馈（如 G13）先行处理（G0），不拖到 Phase G。

## 5. 建议顺序与时间盒

| 顺序 | 阶段 | 建议投入（硬上限） | 依赖 | 价值/理由 |
|---|---|---|---|---|
| 0 | **G0** 菜单二级入口可达性（用户 21:34 反馈） | 0.5 小时 | 用户步骤确认（可选） | 用户刚报的堵塞；先于 E |
| 1 | **E** 真实输入闭环 | 1 小时 | 用户批准或用户手动（E2b/E2c） | 把最悬的 C3 结掉；无批准也能走 E2a/E1 留档 |
| 2 | **F** 键盘可达性 + 质量基线 | 2 小时 | 无 | 用户可感知、可测，直接回应 G7/G4/G5/G9 |
| 3 | **G** Menu P3 | 2 小时 | 无 | 直接回应「菜单只读」的主要功能缺口 G6 |
| 4 | **H** 发布准备 v2 | 2 小时 | F/G 之后（测试数定稿） | 资产完整性 G3/G10；仍不发布 |
| 5 | I（可选） | ≤1 小时 | 新证据 | 没证据不启动（不计入默认 8 小时） |

**默认时间盒（单一墙钟）**：用户回复「按 v36.0 自主推进」且未给 deadline 时，**从授权起 8 小时**（G0 0.5 + E 1 + F 2 + G 2 + H 2 = 7.5 小时，留 0.5 小时缓冲），到点立即收口（写清已完成/未完成）；用户给的 deadline 优先。按上表顺序，每阶段硬上限 = 表内小时（含 gate ≈6 分钟/轮、clean-clone ≈1–2 分钟、reviewer 时间）；到上限未达成就写「未达成（原因）」并转下一阶段。**「回合」定义**：一次完整闭环（改码 → 测试 → 门禁 → 文档 → 复核），排期以小时为准、不以轮次计时。
**阶段出口**：上一阶段 DoD 达成即进下一阶段；未达成就写「未达成（原因）」后进入下一阶段（不占后面时间）；每阶段独立提交，可单独 revert。
**依赖与顺序**：E 未通过不阻断 F/G（但 G1 状态不得改）；若先 F 后 G，G 新增行的 Tab 顺序要纳入 F1 同一焦点序并补测试；`--layer release` 最终一次要在 F/G 之后（依赖最终测试数）。

## 6. 验收总则（DoD）

1. 每个 Phase 的 DoD 逐条打勾，有实测数字与日志；未达成的写成「未达成（原因）」，不降级为已实现。
2. 全量 gate：0 failed；文档数字分别与实测 collect、实测源 `def test_` 一致（684 与 670 是两个统计口径，不要求相等）；新测试点能解释；无新增未解释 skipped/warning（v35 基线：全量 1 warning；无字体 5 skipped）；旧默认像素 hash 回归通过（基线 = `tests/test_ui_realscreen.py` 已有整图 golden `sha256[:12]`：`e0759a4e8bcd` / `dcf0486b6de0` / `acf18b8f0e38` + 字段/文字 golden；执行前抄入报告，不靠口头）。
3. clean-clone（zip 解包到新目录）通过；`doc_guard` 0 命中；`consistency_check` / `doc_audit` 一致；`release_check --strict` READY。
4. 独立 reviewer-v36：0 Blocker / 0 剩余 Major（Major 必须闭环，Minor 记录）。
5. 文档与日志数字一致；历史 v35 收据未被改写；边界声明齐全。
6. 终止条件：全部 DoD 达成，或时间盒/用户 deadline 到 — 无论哪种，写最终收口并停止；未达成逐条列「未达成」，不得称完成。

## 7. 风险与应对

| 风险 | 概率 | 影响 | 应对 |
|---|---|---|---|
| E2b 系统输入仍要不到审批/再次超时 | 高 | E 无法升级为 OS 级 | E2c 用户手动；做不到就如实「未验」，不绕过 |
| Tab 焦点改动触碰默认像素 hash | 中 | 回归 | 无焦点时默认渲染逐字节不变 + 显式 hash 单测 |
| 手册依据不足 / PDF 文本层错列 | 中 | Menu P3 选组错 | 只用渲染页（m106 已证），逐条页码；优先纯枚举组 |
| 可复现 zip 做不到完全一致 | 中 | H1 不达标 | 记录差异来源；记 H1 未达成（不通过），不硬凑 |
| 无法用干净机 / Sandbox | 高 | 干净环境验证不完整 | 最小环境验证 + 如实「非干净机」；记 H3 未达成，不冒称干净机通过 |
| 时间盒不够 / 阶段延展 | 中 | 收口不完整 | 每阶段独立收口；上限即停；下轮可续 |
| 文档数字漂移 / 占位残留 | 中 | doc_guard fail | `collect_receipts` 抽数 + `doc_guard` + 复核 |
| reviewer 新 Blocker/Major | 中 | 返工 | 修复并复审；0 剩余 Major 才收 |
| 测试数变化 → release_check/doc_guard 硬编码连锁失败 | 高 | 门禁假红 | F6 同步 v36 文档 + `release_check`/`doc_guard` 的 v35 硬编码 |
| F/H 范围过大 → 半成品 | 中 | 收口不完整 | §3 范围分级；每阶段最低可交付；其余顺延并记未达成 |
| Tk 焦点测试 flaky / 环境噪声 | 中 | 假红 | 不依赖焦点等待；关键断言重测 3 次 |
| 测试环境权限 / 临时目录残留 | 低 | 偶发失败 | 用 `tmp_path`；清理 `c2probe_*` |

## 8. 授权方式（尚未执行）

- **本文件只是设计稿**：未创建 goal、未改任何产品代码/测试、未执行任何 Phase；仓库只多一份计划文档（+ 索引指针）。
- 用户可回复：
  - 「**按 v36.0 自主推进**」→ 从 Phase E 开始，按 §5 顺序 + 默认时间盒（建议同时给 deadline，如「到 08:30」）。
  - 「**开始 Phase E**」/「先 F」/「只做 G + H」→ 指定范围。
  - 「**批准系统输入**」→ 仅授权 E2b 的 `useSystemInput:true` 探针（聊天授权只是前提；还须当次 CUA `useSystemInput` 审批通过；30s 超时/被拒 = 未验，不重试）。
  - 「不做了，只保留计划」→ 到此为止。
- 可选 goal 文本（参考，用户在回复里用方括号替换）：

```text
在 477f42c 基线上按 docs/PENTAX-K3II-长期自主完善计划-v36.0-2026-12-20.md 自主推进 Phase E → F → G → H；不发布、不改固件/引擎/默认像素；系统输入需先取得用户批准，未验不冒充通过；到 [deadline] 或 8 小时上限收口，产出收口/验收/复核并停止。
```

## 9. 附录

### 9.1 基线复现命令（本机）

- collect：`python -m pytest --collect-only -q -o addopts= -p no:cacheprovider`（在 `pentax/` 下；需 `PYTHONPATH=_analysis/sandbox_shim`、可写 TEMP、`PYTHONUTF8=1`）→ 本次核对 **684** / 0.32s。裸 `python` 可能是 WindowsApps stub → 用 `py -3.13` 或绝对路径。
- `python tools/doc_guard.py` → 12 文件 0 命中（本次核对）。
- `python tools/ci_local.py --layer docs|fast|full|release`（release 为 v36 新增的候选）。
- `python tools/release_check.py --strict --portable-zip _analysis/refs/portable_v35/PENTAX-K3II-v35.0-portable.zip`。
- `python run_ui.py --realscreen --auto --float-monitor --body-window --controls-window`；`python run_ui.py --ui-info`。
- 一键启动：双击 `启动-PENTAX-K3II模拟器.bat`（等价上面四窗命令；自动探测 Python 3.13；额外参数透传，例如 `... --ui-info`）。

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

## 10. 评审与修订（v1.1 · 2026-12-20 19:05）

> 用户 18:23「检查这份计划是否完善」。先自查（18:35），再请独立 reviewer 复核 v1 原稿；结论：**v1 不能直接执行**。已按评审修订为 v1.1（本节汇总，正文已同步）。仍是设计稿，未执行。

### 10.1 结论

- v1 有 **5 处事实/口径错误** + 十余处缺口（可判定性、时间盒、版号/门禁连锁、依赖与许可、授权 vs CUA 审批混同）。
- v1.1 已修（10.2 / 10.3）；**修订后可作执行依据**（仍需用户授权）。
- 留待执行期：实测数字、用户决定（deadline、LICENSE 选择、是否批准系统输入）。

### 10.2 事实更正（正文已改）

| 项 | v1 原稿 | 核实后（证据） |
|---|---|---|
| 宿主快捷键 | 9 项 | **12 项**：`k3ii/ui/keybindings.py` `DEFAULT_ROWS`（F5–F11、`[` `]` `,` `.`、Ctrl+R） |
| 期望输入序列 | `MENU → 4WD → 4WOK → 4WR → 4WOK → MENU`（到不了 jpeg_pixels） | **`MENU → 4WD×2 → 4WOK → 4WD → 4WR（24M→14M）→ 4WOK → MENU`**。A1 行 0/1/2 = Exposure Mode / Memory Card Options / Image Capture Settings；子菜单 0=File Format、1=JPEG Recorded Pixels（realscreen.py:2232、hostmenu.py:47–59、24–29） |
| Playback 菜单 | 「p.16+ 未做」 | **B1 Playback 页签 6 顶层行已在**（hostmenu.py:149–161）；缺的是 p.16+ 回放操作/子页 |
| 测试数「一致」 | collect 与源 `def test_` 一致 | 两个口径：collect **684** ≠ 源 `def test_` **670**；改为「各自与实测一致」 |
| `doc_guard` 0 命中 | 以为覆盖 v36 | 只 glob v35 文档 → 纳入 F6/H5 扩到 v36，否则是空真 |

复核无误：684（0.32s）、16 个 HostParams（3 个接菜单）、5 主题（`UI_THEMES`）、22 UI focused 181（FOCUSED 24 文件 203 = 181 + C4 5 + session 17）、8 个候选组及子项数、无 `<Tab>`/`takefocus`/`focus_set`、`real_input_probe.py` 现有 `--seconds`/`--log`/`--ui-theme`、`ci_local` 只有 docs/fast/full、pytest-cov 7.1.0 / coverage 7.13.5、zip 43,053,315B / `491efc72…382ac1b` / 1,887 entries、release_check strict READY。

更正后的序列已用 `HostMenuModel` 纯逻辑实跑验证：`4WD×2` → root_index 2（Image Capture Settings）→ `4WOK` → sub_index 0（File Format）→ `4WD` → JPEG Recorded Pixels 24M → `4WR` → 14M → `4WOK` → confirm（回 root）→ `MENU` → exit。

### 10.3 已补的缺口（v1.1 正文落点）

1. **时间盒统一**：单一墙钟 **8 小时**（授权起）+ 每阶段硬上限 E 1h / F 2h / G 2h / H 2h；定义「回合」；预算含 gate ≈6 min/轮、clean-clone、reviewer。
2. **定量判据**：F4 WCAG 2.1 AA 4.5:1 / 大字 3:1；F5 三次中位 首帧 ≤3s / auto 步间隔 ≤100ms / 按键→重绘 ≤100ms；F6 coverage 不低于基线 −2pp；doc_links 先测基线后 0 新增（范围 + 排除）。
3. **诚实「未达成」**：H1/H3 做不到 = 未达成（不通过）；H 有未达成只记「部分达成」；新增 §2.1-8 完成判据（P0 有判定终态 + F/G/H 必做项）。
4. **G-c 与旧 hash 冲突**：**不改旧默认值**（A1 root HDR 仍 `HDR AUTO`，detail 仍 `Off`），只加 `manual default` 说明；G-e 白名单。
5. **版号/门禁连锁**：默认升 **36.0.0**；H5 同步 `release_check` 的 `version==35.0.0`、`REQUIRED_DOCS`（19 个 v35）、`check_doc_counts`（读 v35 入口/README 的 684）；F6 提示：测试数一变 `test_count_docs` 就红 → 同步 v36 文档/工具，**不得回退测试数**。
6. **依赖/许可**：新增 **G12**（无 `LICENSE`、无 `requirements.txt`/`pyproject.toml`/lock）；H2 补 lock（精确版本 + sha256 + 平台指纹）、全量第三方许可（CPython/Pillow/unicorn/Tcl-Tk/OpenSSL/sqlite 等逐组件文件+来源+hash）、SBOM 不是锁。
7. **授权 vs CUA 审批**：聊天「批准系统输入」只是前提；还须当次 CUA `useSystemInput` 审批真正通过；30s 超时/被拒 = 未验。E2b 仅本会话单次探针。
8. **reviewer 机制**：独立 subagent（不参与实现）审 diff/证据；每阶段末 + 收口；复审 ≤2 轮；Blocker/Major 定义；0 Blocker / 0 剩余 Major 才收。
9. **风险表修正**：0 剩余 Major 才收（不再「记录也可」）；新增「测试数变化 → 门禁连锁」「F/H 过载」「Tk 焦点 flaky」；「连续 3 次阻塞」定义尝试单位。
10. **其它**：F 范围分级（F1–F2 必做、F3–F5 尽量、F6/F7 可顺延）；阶段出口与依赖顺序（F/G 的 Tab 顺序、release 层最后跑）；`doc_links` 范围；裸 `python` stub → `py -3.13`/绝对路径；E DoD 通过定义；E2c 回传 `_analysis/real_input_probe.log`。

### 10.4 仍需执行期决定 / 用户

- 实测：新增测试数（估 ≥696）、coverage/perf 数值、zip 可复现性、E 的 OS 级结果。
- 用户：deadline（默认授权起 8h）、LICENSE 选择、是否批准系统输入。
- 默认假设：升 36.0.0；新增 `--layer release`、`tools/perf_probe.py`、`tools/doc_links.py`。
- **本文件仍是设计稿：未创建 goal、未执行。**


## 11. 用户验收反馈追加（v1.2 · 2026-12-20 21:45）

> 用户 21:34 检查刚启动的四窗 UI 后：「**menu中的二级菜单仍然无法进入，进行分析，完善计划**」。
> 证据与全文：`_analysis/m125_menu_second_level_feedback.md`。

### 11.1 复现与判读

- 环境：HEAD `28650cf`；同启动命令（`--realscreen --auto --float-monitor --body-window --controls-window`），2560×1440 / work 2560×1392 / DPI 1.0 / origin；用户关窗后 job exit0。
- **可以进入**（真实 `EmulatorSession` + 真 `InputBridge.tap_matrix` 固件采样 + Tk `event_generate('<Button-1>')`；非 v35 smoke 的假 bridge）：
  - `KEY90 → 4WD×2 → 4WOK` → layer `image_capture`（sub 0）→ `4WD` → jpeg_pixels → `4WR` 24M→14M → `4WOK` → root `confirmed`。
  - A1 HDR Capture（4WD×5 → 4WOK）→ detail `hdr`；A2 Lens Correction（4WOK）→ detail `lens_correction`；`PLAY → MENU` B1（4WOK Slideshow）→ detail `slideshow`。
  - `--auto`（1500ms）+ 三面板同条件复测也通过；`4WL` 14 页签循环正常。
- **可发现性缺口（更可能解释「无法进入」）**：
  - 91 顶层行仅 **14 行有 ▶**（13 detail + 1 可调子菜单；A1 2 / A2 3 / A3 2 / A4 4 / B1 1 / D1 1 / D2 1）；**77 行 4WOK 只给英文 notice**；C1、D3、D4、E1–E4 共 **7 页** **0** 个 ▶ 行。
  - A1 默认高亮第 0 行 `Exposure Mode` 无 ▶ → 直接 4WOK 只见 `host demo (P2): read-only catalog row; no host subpage`；要 4WD 到第 3 行 `Image Capture Settings` 或第 6 行 `HDR Capture` 再 4WOK。
  - 屏幕行不可点（`screen_canvas` 无 Button-1 绑定）；无键盘 Enter/方向键；hint 固定 `4WOK: open` 未说只对 ▶ 行；help 很长；detail 全只读。
  - 旧测试网没抓到：`v35_menu_event_smoke.py` 用假 bridge；其余直调 `handle_key` 或合成 `_on_matrix_tap` dict；无「真 session + 真桥 + Tk 点击」E2E。
- **待确认**：若用户确按 `4WD×2 → 4WOK` 仍失败，则与本次复现不符 → 需要用户步骤/截图，按 bug 处理（G0-a），不预设结论。

### 11.2 对计划的修改（已写入正文）

- **新增 G13**（§1.2，用户验收实报）+ §1.6 诊断摘要；§1.5 映射 → Phase G0。
- **新增 Phase G0**（P0-反馈 · 上限 0.5h，§3，置于 Phase E 前）：G0-a 用户步骤取证 → G0-b 提示/引导（动态 hint、中文 notice、▶ 图例、help 三步）→ G0-c 可选屏幕行点击/Enter=4WOK → G0-d 自动化（14 ▶ 全进入 / 77 非 ▶ 仅提示；真实 session Tk E2E）→ G0-e 回归 + 用户复验。
- §2.1 新增终态 8（菜单二级入口可达）；§5 顺序 **G0 → E → F → G → H**（0.5+1+2+2+2 = 7.5h，8h 含 0.5h 缓冲）；§4 新增「用户验收反馈优先」。
- 不改：状态机既有语义、默认像素；只动提示/引导与测试网（改页面文字走白名单 + hash 对照）。

