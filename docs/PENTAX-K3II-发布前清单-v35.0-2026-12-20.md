# PENTAX K-3 II 固件模拟器 · v35.0 发布前清单（发布候选证据；**未发布**）

> 日期：2026-12-20；版本 **35.0.0**；性质：**本地发布前检查/证据，不是发布公告**。**未公开分发、未上传、未签名、未打 tag、无 remote push；未经用户另行明确批准不得发布。** 所有 UI 路线为宿主演示/近似版式/示例值/占位，不冒充真机/固件像素。

## 1. 发布决策（当前）

- **NO-GO for public release（不发布）**：用户要求不发布；以下发布前限制仍存在/需另行批准：
  1. **C3 真实系统输入 smoke 未验证**：CUA 后台 click 不达 Tk、`app.activate()` 被 Windows `FOREGROUND_DENIED`；未绕过/未用自写 SendInput 伪造；需用户将目标窗口置前重跑（m112）。
  2. **便携包限制**：仅在已安装 Python 的同一 Windows x64 主机/96DPI 单屏验证（`-sE` 隔离 + zip 解包实测）；未在无 Python 的干净 Windows 镜像/非 Windows/ARM 验证；未双击 `run_portable.bat` 验证交互关闭；未签名；zip 非字节可复现（SHA 仅本次构建）；unicorn wheel 未附独立 license 文本（已记录缺口，再分发前需补齐）。
  3. **真实 DPI/多显示器**：真实 125%/150% DPI 显示器/多显示器未验证；`--sim-workarea/--ui-scale` 是显式模拟；C2 仅保证 anchor 在主屏外时面板不越出主屏工作区，不声称跨屏排布。
  4. **固件自然链路未解锁**：Phase A E1/E2/E3 全负（m114）；UI 全部宿主演示/宿主绘制；不声称自然出帧/真机菜单/真实拍摄/Playback。
  5. **长稳范围**：soak 30/90/300s 仅本机 96DPI 单屏 origin 四窗 `--auto`；未在小时级/多主题/多缩放/多实例外推无泄漏；未做真实菜单交互 soak。
  6. **AV 噪声**：全量 gate 仍有 149 行 Windows fatal exception access violation 噪声（既有环境/unicorn 边界；退出码 0、测试全过；未声称完全消除）；常见 1 warning。
  7. **工程流程**：无远端 CI 服务/无签名基础设施/无自动发布流水线；`tools/ci_local.py` 与 `release_check.py` 是本地分层检查；reviewer 为本会话独立子代理只读复核，不是外部安全/法律审计。

## 2. 必需交付物与状态

| 项 | 路径/值 | 状态 |
|---|---|---|
| 版本 | `VERSION` = `35.0.0`；`k3ii.__version__` = `35.0.0`；`CHANGELOG.md` `[35.0.0]` | 一致（release_check） |
| 当前入口/收口/验收/推进 | `docs/PENTAX-K3II-{当前入口,收口,最终验收,自主推进}-v35.0-2026-12-20.md` | 已填最终 C4/Phase A 收据；Phase D 收据见入口 §9 |
| 系统说明/索引 | `README.md`、`CHANGELOG.md`、`docs/PENTAX-K3II-文档索引-v35.0-2026-12-20.md`、本清单 | 已建 |
| 阶段报告 | `_analysis/m106,m108,m110,m111,m112,m113,m114,m115` 及 reviewer m108/m110/m111/m113 | 入库 |
| 截图 | `docs/images/k3ii-v35-menu-*.png`（B P2）、`k3ii-v35-c2-*.png`（C2 真实窗口）、`k3ii-v35-c4-portable-compact-s125.png`（便携 compact 125%） | 入库；均为宿主演示/模拟标注 |
| Phase A 脚本/输出 | `_analysis/phase_a/{e1_wakecore_origin,e2_core2_diag_probe,e3_workbit_upper_bound}.py` + `*_output.txt` | 入库；只读负结果 |
| Phase D 工具 | `tools/{doc_guard,collect_receipts,ci_local,release_check}.py` + `tests/test_d_engineering.py` | 入库；离线/只读，不发布 |
| C4 工具 | `tools/{build_portable,ui_soak}.py` + `tests/test_c4_tooling.py` | 入库 |

## 3. 只读资产（不可变；release_check 校验）

- `_analysis/p0_image.bin`：16,838,656 B；SHA-256 `1b87bf35b290e4b4e8910beb4055c34f97504b65e249ad65e5ccc0402bd14cfc`（必需，gitignored，不进仓库）。
- `_checkpoints/boot.k3s`：859,973 B；SHA-256 `9bbf202b4ada8b9de6e26d971cb0f7a753e86a836b875808598cdd81b16add42`（可选；缺失→cold 状态面板；gitignored）。
- 已结案逆向基线/默认像素 hash 未被本轮修改；Phase A 运行前后 sha256/mtime 不变（m114）。

## 4. 测试/门禁证据（最终 C4；Phase D 见入口 §9）

- collect **684**（Phase B 648 + C1 10 + C2 15 + C4 5 + D 6）；源 `def test_` **670**；22 UI focused **181**；C4 +5；D +6（D 工具 6 tests 已全过）。
- Phase D 最终（HEAD `1a2db2d`，04:11:23）：gate **684 passed / 0 skipped / 1 warning / 370.46s**；四项 401.9s；AV149；exit0；辅助/无字体 **204 passed,5 skipped / 23.13s**；clean-clone zip **10,720,049B** / tracked **4095** / initial **4097**（collect684 2.09s / focused192 23.1s / fast31.1s / demo11.2s）；reviewer-v35-d Addendum-2：**0 Blocker / 0 剩余 Major；B1/M1/M2 闭环**（余 1 非阻断 Minor 与 Nits）。
- Post-D 加固（m117）：工具加固 + 900s 四窗 auto soak PASS + 120s compact125 四窗可见界 PASS（raw GetWindowRect controls 底733>728 因不可见边框，raw=false 如实留；CUA+DWM 可见界全在1366×728）+ 便携重建（当前 artifact zip 43,053,315B/SHA 491efc72…382ac1b/1,887 entries）；reviewer-e 初轮 0B/2M/4m/3N→修复提交 7f5f9a2 gate **684 passed/358.26s/四项388.5s/AV149/exit0@04:56:35**（`m118_gate_v35_e_7f5f9a2.txt`）；9f40621 文档/注记 + aux exit0 + 无字体204 passed,5 skipped/21.63s + clean-clone zip10,768,969B/tracked4104/initial4106/collect684(1.81s)/focused192(22.1s)/fast30.3s/demo10.7s 全exit0；**reviewer-e Addendum-2：0 Blocker/0 剩余 Major；M1/M2 闭环**；不收外推小时级/多主题/真实菜单交互；不发布。
- C4 最终：HEAD `70db64a` gate **678 passed / 0 skipped / 1 warning / 361.92s**；四项 393.5s；AV149；exit0；verify_evening/selfcheck/demo exit0；无字体 **198 passed / 5 skipped / 17.24s**；clean-clone zip 10,640,722B / tracked4077 / initial4079（collect678 2.17s / selfcheck 3.0s / focused186 18.2s / fast 30.8s / demo 10.8s）；reviewer-v35-c4 addendum M1–M3 闭环，0 Blocker/0 剩余 Major（6 Minor+2 Nit 非阻断）。
- C2 最终：HEAD `94b282e` gate **673 passed / 351.74s**；C1 最终：HEAD `b28ad24` gate **658 passed / 438.28s**；B 最终：HEAD `c639601` gate **648 passed / 385.76s**。
- 注：AV 噪声 149、1 warning 为已知环境噪声；C4 的 C3 负结果与未验证项保留；详细数字以 `_analysis/m113_gate_v35_c4_final.txt` 等及入口 §6/§7 为准。

## 5. 便携构建产物（本地 ignored；不随 git/发布包分发）

- **当前 artifact（post-D 加固重建，m117）** 目录：`_analysis/refs/portable_v35/PENTAX-K3II-v35.0-portable/`（1,887 文件 / 130,636,958B；manifest 前 1,886/130,612,174B；plan 1,883/130,609,951B）；zip：`PENTAX-K3II-v35.0-portable.zip` **43,053,315B（≈41.06MiB）**，**1,887 entries**，SHA-256 `491efc7273c3e2d8141bedf4c5f9b922b2e7fc7f9c4e9bd8c36d0c1dc382ac1b`（仅本次本地构建，非可复现构建）；C4 时 zip 43,038,909B/SHA e4f99069… 为历史。
- 内容：完整 CPython 3.13.12 + Tcl/Tk + unicorn 2.1.4 + Pillow 12.1.1 + 项目代码/工具 + 必需 p0_image + 可选 boot.k3s；无 Windows 字体、无 PyInstaller/单文件 exe、无 docs/tests/refs。
- 许可元数据：unicorn `License: BSD License`（wheel 无独立 license 文本；NOTICES 记录缺口）；Pillow `MIT-CMU`（`licenses/LICENSE` 已随包）；CPython `LICENSE.txt` 已随包；Tcl/Tk 随目录；字体未分发。非法律意见；再分发前须补齐/复核全部许可文本。
- 便携验证：`-sE -B` 隔离；投毒 `PYTHONPATH` 解包副本 `--ui-info/--selfcheck/--screenshot` rc0；zip 解包 `_analysis` 仅 p0_image.bin；`pythonw` 真 None guard 测试通过。

## 6. 发布前检查命令（本地；不上传/不发布）

```powershell
$py = 'C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe'
& $py tools/doc_guard.py
& $py tools/ci_local.py --layer docs
& $py tools/ci_local.py --layer fast
& $py tools/collect_receipts.py --gate _analysis/m113_gate_v35_c4_final.txt --clone _analysis/m113_clean_clone_v35_c4_final.txt --md
& $py tools/release_check.py --portable-zip _analysis\refs\portable_v35\PENTAX-K3II-v35.0-portable.zip --strict
& $py tools/ci_local.py --layer full
```

### 6.1 清单勾选（发布前须由发布负责人另行确认；当前不发布）

- [x] 只读资产哈希/尺寸核对；[x] 版本/CHANGELOG/文档索引；[x] 占位符守卫/本地 docs CI；[x] C4 便携构建与解包隔离验证；[x] C4 soak 30/90/300s；[x] Phase A 负结果归档；[x] C2/C4 reviewer findings 闭环；
- [ ] 用户明确批准公开发布；[ ] 仓库 remote/签名/tag/发布流水线（当前无）；[ ] C3 用户前台重跑真实输入 smoke；[ ] 无 Python 干净 Windows 镜像与交互双击 bat 验证；[ ] 真实 125/150% DPI/多显示器验证；[ ] 补齐 unicorn/完整第三方许可文本；[ ] 可选：固定 mtime 做可复现构建。

**结论：可作为本地 release-candidate 证据集；不满足公开发布条件，也未获发布授权；不发布。**
