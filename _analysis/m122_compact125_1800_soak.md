# m122 · Post-RC compact 125% 四窗 1800s（30 分钟）soak（sim 1366×728，可见界判据）

> 2026-12-20 06:54:38–07:24:42 本机；基线 clean `007a241`（Post-RC 3600s/C3 m121 收据；代码同 7f5f9a2 gate）。只做本地长稳复验；**未改产品/测试/固件**；**未发布/未上传/未签名/无 tag/无 remote**；不将模拟工作区/`--auto` 结果外推真机/真实交互。

## 1. 命令与结果

- 命令：`python tools/ui_soak.py --seconds 1800 --interval 5 --settle 3 --panels --auto --sim-workarea 1366x728 --ui-scale 1.25 --tag compact125_1800 --out _analysis/soak_v35/ui_soak_compact125_1800`（06:54:38–07:24:42）。
- **PASS**：360 采样；4 窗×360；alive 全程；`bounds_stable_after_settle=true`；`all_bounds_in_workarea=true`（DWM **可见外框**判据，sim work `[0,0,1366,728]`，real work `[0,0,2560,1392]`，`simulated_workarea=true`）；`all_getwindowrect_in_workarea=false`（raw 控制窗 `[50,25,732,708]` 底733>728，仍仅是 **5px 不可见 resize border**；与 m117 首轮发现一致并如实保留）；auto_updates=360、auto_update_samples=360；exit_code=0。
- 可见外框（样首全采样稳定）：main **visible [165,8,1036,704]** / float **[9,2,623,470]** / body **[33,26,948,320]** / controls **[57,25,718,701]**；全部在 1366×728 内（右下 max 1201,712 / 632,472 / 981,346 / 775,726）；与 m117 CUA 可见窗口实测值逐项一致。compact 四窗级联、面板覆盖主窗属 C2 已知布局，stable 表示不漂移/不越界。
- 资源：WorkingSet 首→末/最高/最低 **193.17→194.96 / 195.00 / 193.17 MiB**；Private **165.95→167.21 / 167.32 / 165.91 MiB**；CPUΔ **107.86s**；句柄 487–493（t0=493→t300 起 488 平台）；GDI 206–209。
- 产物（入库）：`_analysis/soak_v35/ui_soak_compact125_1800.json`（1,048,382B；含 `visible_bounds`+raw `bounds`）、`.csv`（211,792B）、`.log`（1,355B）。

## 2. 结论与边界

- compact + `--ui-scale 1.25` + 三面板四窗在 sim 1366×728 下 30 分钟自动抓帧连续（360/360）、可见窗口 bounds 稳定在界、内存/句柄/GDI 平台（WS 峰195.00MiB、Private峰167.32MiB、句柄487–493）；补强 m117 的 120s compact 证据；raw GetWindowRect 严格口径仍因控制窗不可见边框 false（非可见越界，文档/JSON 均保留）。
- 仅本机 Windows/默认屏幕/当天 origin 主题/`--auto`/单一 125% 缩放/单一模拟工作区；不构成真实 DPI、多显示器、真实菜单点击/滚轮（C3 仍未验）、无泄漏保证；不外推更长/其他缩放/真实固件。
- 测试计数保持 **684**；无代码/测试改动；文档同步入口 §11/收口 §13/验收/README/CHANGELOG/索引/进度；收尾后 clean HEAD `doc_guard`/`ci_local --layer docs`/`release_check --strict` 复核。**未发布**。
