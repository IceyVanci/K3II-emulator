# m125 · 用户验收反馈：菜单二级入口「无法进入」的复现与判读（2026-12-20 21:45）

> 触发：用户 21:34 在检查刚启动的 v35.0 四窗 UI 后反馈：**「menu中的二级菜单仍然无法进入，进行分析，完善计划」**。
> 基线：HEAD `28650cf`（v36.0 计划 v1.1，docs-only；代码同 477f42c）。本文件只读分析，不改产品/测试。
> 对应计划：v36.0 v1.2 §1.2 G13、§1.6、§3 Phase G0、§5、§11。

## 1. 复现环境

- 启动命令（与用户看到的同一启动）：`run_ui.py --realscreen --auto --float-monitor --body-window --controls-window`
- 实测屏 2560×1440 / work 2560×1392 / DPI 1.0；origin 主题；4 窗 onscreen；用户关窗后 job completed exit0。
- 复现工具（本机 ignored 临时脚本，未入库）：`_analysis/_probe_submenu.py`（真实 session + 真 InputBridge 直调）、`_analysis/_probe_tk_menu.py` / `_probe_tk_menu_auto.py`（真实 session + TkApp + `key_canvas.event_generate('<Button-1>')`）、`_analysis/_probe_tk_menu_detail.py`（detail 页多点）、`_analysis/_probe_menu_arrow_counts.py`（▶ 行计数）。
- 关键：**没有用假 bridge**（v35 smoke 用 fake `tap_matrix` 返回 press/release=1）；这里 `InputBridge.tap_matrix` 走真实固件 CMatrixSwitchService（0x0209BFE8）采样，并要求 press+release 边沿都成立才调用 `handle_key`。

## 2. 实测：进入路径是通的

### 2.1 真桥直调（`_probe_submenu.py`）

- boot checkpoint 1.38s；`KEY90` → page=menu, layer=root, root_index=0。
- `4WD` → root 1；`4WD` → root 2（Image Capture Settings）；`4WOK` → layer=image_capture, sub_index=0。
- 每次 `tap_matrix` 边沿：4WD mask=0x10 / down.press=0x10 / up.release=0x10 / returned True；4WOK mask=0x01 / press=1 / release=1。`press_ok`、`release_ok` 均 True。

### 2.2 Tk 点击端到端（`_probe_tk_menu.py`；同 launch 条件再测 auto1500 + 3 面板也通过）

- 启动后 page=status。`KEY90` → menu A1 root0（Exposure Mode）。
- `4WD` → root1；`4WD` → root2；`4WOK` → layer=image_capture sub=0（File Format）。
- `4WD` → sub1（JPEG Recorded Pixels）；`4WR` → notice `JPEG Recorded Pixels: 14M`，`host_params.value('jpeg_pixels') == '14M'`。
- `4WOK` → layer=root, root_index=2, notice `confirmed (host demo): JPEG Recorded Pixels`。

### 2.3 detail 子页也通（`_probe_tk_menu_detail.py`）

- A1 `4WD×5` → root5 HDR Capture → `4WOK` → layer=detail, detail_item_id=hdr；MENU 回 root。
- `4WR` → A2 → `4WOK`（root0 Lens Correction）→ layer=detail, detail_item_id=lens_correction。
- `PLAY` → pb_std → `KEY90` → menu B1 → `4WOK`（Slideshow）→ layer=detail, detail_item_id=slideshow。
- `4WL` 循环 A1→E4 等页签切换正常。

## 3. 但可发现性/可达性有真实缺口（最可能的解释）

1. **91 个顶层行只有 14 行可进入**：A1 2、A2 3、A3 2、A4 4、B1 1、D1 1、D2 1；其中 13 个只读 detail + 1 个 Image Capture Settings 可调子菜单。**77 行 4WOK 只给 notice**；C1、D3、D4、E1–E4 共 7 页 0 个可进入行。
2. **A1 默认高亮第 0 行 Exposure Mode 无 ▶**：直接按 4WOK 只会看到 `host demo (P2): read-only catalog row; no host subpage`（10px 橙字、英文、覆盖原 hint）——看起来就像「进不去二级菜单」。要 4WD 到第 3 行 Image Capture Settings 或第 6 行 HDR Capture 再 4WOK。
3. **屏幕行不可点**：`screen_canvas` 无 Button-1 绑定（全 app 无）。点菜单文字/▶ 没有反应；须点下方虚拟键条的 **4WOK**。help 长文里有「屏幕上的弧线…不可点」，但菜单上下文顶层没点明。
4. **无键盘 Enter/方向键**：`<KeyPress>` 仅绑定宿主快捷键（F5–F11 等）；按键盘回车/方向键无动作。
5. **hint 泛化**：根页 hint 固定 `4WU/4WD: select · 4WL/4WR: tabs · 4WOK: open · MENU: exit`，没说 `open` 只对带 ▶ 的行有效；▶ 很小。
6. **进入 detail 也全只读**：只有 Image Capture Settings 3 个 HostParams 可改；其余 detail 是手册默认/示例，`4WL/4WR/4WOK` 只提示。用户可能「进入了」但觉得什么也没发生。
7. **旧测试网没抓到**：v35 的 `v35_menu_event_smoke.py` 用假 bridge（`tap_matrix` 恒 press/release=1），其余是 `src.handle_key` 直调或 `_on_matrix_tap` 合成 dict；没有「真实 session + 真 InputBridge + Tk 点击」的 E2E。

## 4. 判读

- 状态机、真实固件矩阵采样、Tk `<Button-1>` 点击链三者**都工作**；没有复现到「按对步骤也进不去」的硬故障。
- 最可能：用户停在无 ▶ 的默认行按了 4WOK，或在屏幕上点了菜单行/用了键盘；也可能浏览的页签本来 0 个可进入行。
- **不能据此否定用户**：如果用户确实按了 `4WD×2 → 4WOK` 仍失败，则属未复现 bug，需用户当时的步骤/截图再查（G0-a）。
- 无论哪种，都是**可发现性/引导**与**E2E 测试网**的缺口：应列 G13，先于 Menu P3 的 Phase G0 处理。

## 5. 计划落点（v1.2 已改）

- §1.2 **G13**；§1.6 诊断摘要；§2.1 新增终态 8；§3 新 **Phase G0**（上限 0.5h）；§5 顺序 **G0 → E → F → G → H**（0.5+1+2+2+2=7.5h，8h 含 0.5h 缓冲）；§11 反馈追加。
- G0：a 用户步骤取证 → b 提示/引导（动态 hint、中文 notice、▶ 图例、help 三步）→ c 可选屏幕点击/Enter 别名 → d 自动化（14 ▶ / 77 非 ▶ 全遍历 + 真实 session Tk E2E）→ e 回归/用户复验。
- 未改产品代码；未执行计划。

