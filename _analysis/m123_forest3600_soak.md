# m123 · Post-RC 一小时（3600s）四窗 auto soak（forest 主题）

> 2026-12-20 07:25:29–08:25:32 本机；基线 clean `183bb01`（m122 compact125 1800s 收据；代码同 7f5f9a2 gate）。只做本地长稳复验；**未改产品/测试/固件**；**未发布/未上传/未签名/无 tag/无 remote**；仅本机/本主题/`--auto`，不外推真实交互/真实 DPI/更长时间。

## 1. 命令与结果

- 命令：`python tools/ui_soak.py --seconds 3600 --interval 5 --settle 3 --panels --auto --theme forest --tag forest3600 --out _analysis/soak_v35/ui_soak_forest3600`（07:25:29–08:25:32）。
- **PASS**：720 采样；4 窗×720；alive 全程；`bounds_stable_after_settle=true`；raw GetWindowRect 与 DWM 可见外框均全在 work 2560×1392（`all_bounds_in_workarea=true`、`all_getwindowrect_in_workarea=true`；四窗最终 bounds 同前：main[8,8,1050×1332]/float[1061,7,529×447]/body[1061,668,804×319]/controls[1579,7,601×665]）；auto_updates=720、auto_update_samples=720；exit_code=0。
- 资源：WorkingSet 首→末/最高/最低 **192.86→194.61 / 194.77 / 192.86 MiB**；Private **166.25→167.22 / 167.26 / 166.25 MiB**；CPUΔ **214.44s**（≈6.0% 单核时间）；GDI 204–210；句柄 487–499（t0=490→t360–1440=488→t1800–3240=498 平台；+10 后平台，非持续增长；max499）。
- 趋势抽样（WS MiB）：t0 192.86 → t450 194.61 → t900 194.39 → t1350 194.27 → t1800 194.62 → t2250 194.48 → t2700 194.49 → t3150 194.59；无单调爬升。
- 产物（入库）：`_analysis/soak_v35/ui_soak_forest3600.json`（2,080,138B；含 visible_bounds+raw bounds）、`.csv`（386,526B）、`.log`（1,355B）。

## 2. 结论与边界

- 与 m121 的 origin 3600s 同量级：本小时森林主题四窗 `--auto` 720/720 连续抓帧、bounds 稳定、WS 维持 ~193–195MiB（峰194.77 < 195MiB）、Private 峰167.26MiB、句柄/GDI 平台；无主题相关的持续增长/布局漂移。与 m119 forest600s、m121 origin3600s 相互补充；跨轮绝对基线不直接合并（本轮 WS 起192.86 vs origin轮197.0）。
- 仅本机 Windows/默认工作区/forest 主题/`--auto`；不证明真实菜单点击/滚轮（C3 仍未验）、真实 DPI/多显示器、真实固件像素、更长时间无泄漏；不外推。
- 测试计数保持 **684**（源 def 670；无代码/测试改动）；文档同步入口 §11/收口 §13/验收/README/CHANGELOG/索引/进度；收尾提交后 clean HEAD `doc_guard`/`ci_local --layer docs`/`release_check --strict` 复核。**未发布**。
