# m68：Playback 11 键真实鼠标实点（2026-12-18 03:34–03:39 本机）

> 依据：v20.0 A4；独立审计 §0 第8项 / R2（v19 的 11 键 / Playback 无真实鼠标证据）。
> 结论：**32/32 次点击 guard=OK、0 SKIP，11 键全覆盖；从 status 到 Playback 全页组的状态转移全部与设计一致；M1 路径经真实点击复验。**

## 1. 开窗 / CUA 尝试（诚实记录）

- 03:34:00 `run_ui.py --realscreen` 打开 Tk 窗口（标题 `PENTAX K-3 II 固件模拟器 · 虚拟界面`；CUA listApps 见 python；screenshot 800×572）。CUA `getCapabilities`: platform windows, accessibility/screenRecording true, systemInput true, sessionLocked false。
- CUA `win.click([240,528])`（PLAY 的截图坐标）dispatch=true，但 `_analysis/frame_realscreen.png` 仍是 `status`（sha `efca484d9370`）→ **Tk 对默认窗口消息点击无反应**，不能当证据。
- CUA `win.click(..., useSystemInput:true)` → `SYSTEM_INPUT_APPROVAL_TIMED_OUT`，**没有发出输入**；按提示不再重请求。
- 改用本项目 m51 已用过的真鼠标方法（ctypes `SetCursorPos` + `mouse_event(2/4)`；新脚本 `_analysis/m68_playback_click_probe.py`），每一步有同样守卫：`GetForegroundWindow()==主窗` 且 `WindowFromPoint==key_canvas(TkChild 640×132)` 且祖先==主窗；不满足就 SKIP、不点。
- CUA 仅用于窗口观察/截图（本报告截图）。

## 2. 探针

- 键条 = `k3ii.ui.keylabels.REALSCREEN_KEY_ORDER` 11 键（6 直读 + LIVE + PLAY + 4WL/4WR/4WOK）；按钮中心由 640×132 canvas 的 6 列网格算；每次点击重新取 canvas 屏幕矩形（窗口会被 restore 移/改宽）。
- 页面识别：对 16 个可达画面（status/panel/select/liveview/pb_std/pb_none/pb_select0..4/pb_hist/pb_hist_rgb/pb_detail_p1/p2/movie）现场 render 算 sha[:12]；读 `_analysis/frame_realscreen.png` 的 sha 对照。不用旧 4 页 hash 表。
- 脚本 0 SKIP、32 guard=OK；完整原始日志见 [`m68_click_log.md`](m68_click_log.md)（同 `m68_click_log.txt`，gitignored）。

## 3. 点击结果（32 次，按实际日志）

| 时刻 | 键 | 屏幕坐标 | 点击前 | 点击后 |
|---|---|---|---|---|
| 03:36:47 | PLAY | (379,710) | status | → pb_std |
| 03:36:50 | KEY8F | (682,647) | pb_std | → pb_select0 |
| 03:36:52 | 4WR | (709,710) | pb_select0 | → pb_select1 |
| 03:36:54 | 4WOK | (814,710) | pb_select1 | → pb_detail_p1 |
| 03:36:56 | KEY91 | (1008,647) | pb_detail_p1 | → pb_detail_movie |
| 03:36:58 | KEY8F | (872,647) | pb_detail_movie | → pb_select1 |
| 03:37:01 | KEY8F | (709,647) | pb_select1 | → pb_detail_movie |
| 03:37:03 | 4WR | (872,710) | pb_detail_movie | → pb_detail_movie |
| 03:37:05 | 4WL | (767,710) | pb_detail_movie | → pb_detail_movie |
| 03:37:07 | 4WOK | (977,710) | pb_detail_movie | → pb_detail_movie |
| 03:37:09 | PLAY | (662,710) | pb_detail_movie | → status |
| 03:37:12 | KEY8F | (577,647) | status | → panel |
| 03:37:14 | KEY8F | (635,647) | panel | → select |
| 03:37:16 | KEY8F | (624,647) | select | → status |
| 03:37:18 | LIVE | (266,710) | status | → liveview |
| 03:37:20 | LIVE | (374,710) | liveview | → status |
| 03:37:23 | AF | (253,647) | status | → status |
| 03:37:25 | S1 | (360,647) | status | → status |
| 03:37:27 | S2 | (484,647) | status | → status |
| 03:37:29 | KEY90 | (675,647) | status | → status |
| 03:37:31 | PLAY | (371,710) | status | → pb_std |
| 03:37:34 | KEY8F | (682,647) | pb_std | → pb_select0 |
| 03:37:36 | 4WR | (709,710) | pb_select0 | → pb_select1 |
| 03:37:38 | 4WR | (709,710) | pb_select1 | → pb_select2 |
| 03:37:40 | 4WOK | (814,710) | pb_select2 | → pb_hist |
| 03:37:42 | 4WR | (751,710) | pb_hist | → pb_hist_rgb |
| 03:37:44 | 4WL | (646,710) | pb_hist_rgb | → pb_hist |
| 03:37:47 | 4WL | (646,710) | pb_hist | → pb_hist_rgb |
| 03:37:49 | KEY8F | (751,647) | pb_hist_rgb | → pb_select3 |
| 03:37:51 | 4WR | (709,710) | pb_select3 | → pb_select4 |
| 03:37:53 | 4WOK | (814,710) | pb_select4 | → pb_none |
| 03:37:55 | PLAY | (409,710) | pb_none | → status |

### 覆盖与关键观察

- 11 键全覆盖：PLAY、KEY8F、4WR、4WL、4WOK、KEY91、LIVE、AF、S1、S2、KEY90。
- PLAY：status→pb_std（03:36:47）；从 Playback（pb_detail_movie / pb_none）按 PLAY 都回原页 status；第二次进入正常。
- Playback 浮层：pb_std→KEY8F→pb_select0→4WR→blank select1→4WOK→pb_detail_p1→KEY91→pb_detail_movie→KEY8F→pb_select1→KEY8F→**pb_detail_movie**（M1 修复路径；`9d1aaa014981`，不是 Still）。
- Movies 单页 no-op：pb_detail_movie 下 4WR/4WL/4WOK 三次点击页面均不变。
- DISP 三态：status→panel→select→status（3 次 KEY8F）。LIVE：status→liveview→status。AF/S1/S2/KEY90 在 status 不改页。
- Histogram：pb_select2→4WOK→pb_hist→4WR→pb_hist_rgb→4WL→pb_hist→4WL→pb_hist_rgb（两种键都切）；浮层高亮循环 0→1→2→3→4，confirm 2→pb_hist、4→pb_none。
- 32 次点击的 before→after 全部等于上表（与状态机单测一致）；没有出现错位点击。

### M1 的实点截图（后补一次短序列）

- 03:38:08–03:38:21 重放 `PLAY→KEY8F→4WR→4WOK→KEY91→KEY8F→KEY8F`：末态 page=pb_detail_movie / sha `9d1aaa014981`；CUA 截图中 caption 明写 “Playback Mode（Detailed Information Display · Movies）… Movies 28 项，KEY91 切 Still/Movies 为宿主示例”。
- 截图已存 [`docs/images/k3ii-realscreen-m68-m1-cancel.png`](../docs/images/k3ii-realscreen-m68-m1-cancel.png)，sha256[:12] `06ad0df0fe24`（52,536 B，1267×572，CUA 归一化 copy）。
- 截图是 CUA 窗口截图（含 title 栏/caption 行）；不是固件像素、不是真机截图。

## 4. 收尾与边界

- 03:38:2x 用 CUA accessibility tree 的 Close 按钮关闭窗口；之后 python 进程 0、listApps 无 python；两个后台 job 已完结。
- `run_ui.py` 的背景下 job 被 CUA 关闭后 shell 报 exit 1（PowerShell 把 unicorn 的 stderr deprecation WARNING 包成 NativeCommandError）——不是崩溃；无 python 残留。
- **只证明 UI 事件路径（真鼠标）**：不等于固件行为；部分 null 结果（AF/S1/S2/KEY90 不改页、Movies 单页 no-op）只证 page 未变 + guard OK，不是逐像素/整机验证。
- 仍没做的：矩阵采样失败时导航键静默 no-op 的直接实点；CUA systemInput 未获批准（仅尝试 1 次，未重试）。
