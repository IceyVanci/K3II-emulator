# m119 · v35.0 Post-RC 扩展验证：本地 full CI 实际运行 + 1800s 四窗 soak + 600s forest 四窗 soak

> 2026-12-20 05:01–05:50 本机；基线 clean HEAD `1185d08`（Post-D 最终收据；代码/测试同 7f5f9a2 gate）。只做本地复验/更长 soak/证据归档；**未改产品代码/测试/固件/镜像/检查点/引擎**；**未发布/未上传/未签名**；不外推小时级/多主题/真实菜单交互。

## 1. `tools/ci_local.py --layer full` 实跑（首次 full 层端到端）

- 命令：`python tools/ci_local.py --layer full --out _analysis/refs/ci_full_e_logs`（clean HEAD `1185d08`，05:01:15–05:09:51）；结果 **PASS total 516.3s，exit0**；summary/各步日志在 ignored `_analysis/refs/ci_full_e_logs/`（含 `summary.json`，schema ci-local-v1）。

| 步骤 | rc | 秒 |
|---|---|---|
| doc_guard | 0 | 0.05 |
| consistency_check | 0 | 0.72 |
| m41_doc_audit | 0 | 1.62 |
| pytest_full | 0 | 356.32 |
| verify_all | 0 | 21.25 |
| verify_lv | 0 | 10.29 |
| verify_evening | 0 | 112.65 |
| selfcheck | 0 | 2.87 |
| demo_fast | 0 | 10.53 |

- 说明：`pytest_full` 用项目 `pytest.ini` 双 `-q` 只输出进度点（日志 810B 无摘要行），rc=0，collect=684；全部 9 步 rc0、总 516.3s。CI full 是本地分层入口，不等于远端 CI 服务；完整 gate 记录仍以 7f5f9a2 为准（684 passed/358.26s）。

## 2. 1800s（30 分钟）四窗 `--auto` soak（origin）

- 命令：`python tools/ui_soak.py --seconds 1800 --interval 5 --settle 3 --panels --auto --tag auto1800 --out _analysis/soak_v35/ui_soak_1800`（05:10:02–05:40:02）。
- **PASS**：360 采样；4 窗×360；alive 全程；bounds 稳定且 raw GetWindowRect 全在 work 2560×1392（main[8,8,1050×1332]/float[1061,7,529×447]/body[1061,668,804×319]/controls[1579,7,601×665]）；`all_bounds_in_workarea=true`、`all_getwindowrect_in_workarea=true`、`bounds_stable_after_settle=true`；auto_updates=360、auto_update_samples=360；exit_code=0。
- 资源：WorkingSet 首→末/最高/最低 **193.05→194.95 / 195.16 / 193.05 MiB**；Private **166.03→167.52 / 167.76 / 165.96 MiB**；CPUΔ **109.8s**；句柄 487–493；GDI 204–209。产物 `_analysis/soak_v35/ui_soak_1800.{json,csv,log}`（入库；JSON 1,043,148B / CSV 193,095B / LOG 1,355B）。
- 解读：30min 四窗 auto 内存维持 ~193–195MiB 平台（峰值 195.16MiB 未超 900s 的 195.26MiB 水平；Private 峰值 167.76MiB 略高 0.33MiB）、句柄/GDI 不增长；证据范围仅本机/本主题/四窗 auto，不外推更长时间/真实交互。

## 3. 600s（10 分钟）forest 主题四窗 `--auto` soak

- 命令：`python tools/ui_soak.py --seconds 600 --interval 5 --settle 3 --panels --auto --theme forest --tag forest600 --out _analysis/soak_v35/ui_soak_forest600`（05:40:08–05:50:12）。
- **PASS**：120 采样；4 窗×120；bounds 稳定且 raw/可见均全在 work（同四窗固定 bounds）；auto_updates=120、auto_update_samples=120；exit_code=0。
- 资源：WS **193.45→194.96 / 最高 195.51 MiB**；Private **166.65→167.52 / 最高 168.17 MiB**；CPUΔ **35.21s**；句柄 487–493；GDI 204–207。产物 `ui_soak_forest600.{json,csv,log}`（入库；JSON 350,534B / CSV 64,335B / LOG 1,355B）。
- 解读：forest 主题下 10min 自动抓帧/四窗布局/资源同量级（WS 峰 195.51MiB、Private 峰 168.17MiB），未发现主题相关布局或持续增长；仅本机主题渲染演示。

## 3b. 后续 3600s 与 C3 重试（m121）
- 3600s 四窗 origin auto soak **PASS**：720 采样/auto720/720；WS 197.00→197.87/最高198.48MiB；Private最高168.77MiB；CPUΔ217.73s；句柄初始639后回落至540平台；exit0；详见 **m121**。
- C3 再次尝试：activate 后 Win32 实测探针到前台；窗口定向模拟点击不达 Tk；`useSystemInput:true` 等待审批30s超时未执行；未重试/未绕过/未降级；真实输入仍未验；详见 **m121**。

## 4. 结论与边界

- Post-RC 纯复验证据：本地 full CI 9/9 步 PASS；1800s+600s 长稳 PASS；与既有 gate 7f5f9a2（684 passed/358.26s）、clean-clone 9f40621（全 exit0）一致；**测试计数/代码不变（684/源 def 670）**。
- 不外推：soak 仅 `--auto`（真实菜单点击/滚轮未验；C3 仍未验）、主题仅 origin/forest、DPI/工作区默认 2560×1392；未做小时级无泄漏证明；未发布/未签名/无 tag/无 remote；真实 DPI、便携干净机/非 Windows/双击 bat、unicorn license 文本缺口、AV149 仍保留。
- 产物与路径：`_analysis/soak_v35/ui_soak_{1800,forest600}.{json,csv,log}`；`_analysis/refs/ci_full_e_logs/`（ignored 本地日志）；完整 CI full 输出在启动日志 `_analysis/refs/ci_full_e_out.txt`（ignored）。
