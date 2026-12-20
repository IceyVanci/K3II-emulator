# PENTAX K-3 II 固件模拟器 · v35.0 文档索引与历史快照

> 2026-12-20；用于收敛 v35.0 文档入口。当前有效入口：[当前入口 v35.0](PENTAX-K3II-当前入口-v35.0-2026-12-20.md)。历史文档为时点快照，数字/状态不回写；以最新入口/收口/验收与门禁收据为准。

## 1. 当前有效（v35.0）

- 总入口：[当前入口 v35.0](PENTAX-K3II-当前入口-v35.0-2026-12-20.md)（Phase B P2 / C1 / C2 / C3-C4 / A / D 全节与收据）。
- 收口：[收口 v35.0](PENTAX-K3II-收口-v35.0-2026-12-20.md)；最终验收：[最终验收 v35.0](PENTAX-K3II-最终验收-v35.0-2026-12-20.md)；过程记录：[自主推进 v35.0](PENTAX-K3II-自主推进-v35.0-2026-12-20.md)。
- 工程/发布：[发布前清单](PENTAX-K3II-发布前清单-v35.0-2026-12-20.md)、[CHANGELOG](../CHANGELOG.md)、[README](../README.md)、`VERSION`。
- 计划（设计稿，未执行时的历史约束）：[长期自主完善计划 v35.0](PENTAX-K3II-长期自主完善计划-v35.0-2026-12-19.md)；缺失项/方向：[缺失项总表](PENTAX-K3II-缺失项总表-2026-12-05.md)、[方向评估 v9.0](PENTAX-K3II-方向评估-v9.0-2026-12-06.md)。
- 下一版计划（**设计稿 · 未执行**，2026-12-20 再核对）：[长期自主完善计划 v36.0](PENTAX-K3II-长期自主完善计划-v36.0-2026-12-20.md) — 当前不足 G1–G13、Phase G0/E/F/G/H（+可选 I）、时间盒、DoD 与授权方式；v1.1 按独立评审修订（§10）、v1.2 加用户验收反馈 G13/Phase G0（§11）。

## 2. v35.0 各阶段报告与独立复核

| 阶段 | 报告/复核 | 结论摘要 |
|---|---|---|
| B P2 | `_analysis/m106_manual_menu_p2_extract.md`、`m108_v35_menu_p2.md`、`m108_review_v35_b.md` | 5类14页签；91+60行；648 tests；reviewer addendum 0 Blocker/0 新 Major |
| C1 | `_analysis/m109_phase_c_recon.md`、`m110_v35_c1_viewport.md`、`m110_review_v35_c1.md` | viewport/--ui-info；658 tests；M1/M2 闭环 |
| C2 | `_analysis/m111_v35_c2_responsive.md`、`m111_review_v35_c2.md` | 响应式/scroll/--ui-scale/panel_layout；673 tests；M1–M4 闭环、0 剩余 Major |
| C3 | `_analysis/m112_c3_real_input.md`、`m112_c3_input_probe.log` | 真实输入 CUA 负结果（FOREGROUND_DENIED，未绕过/未验证） |
| C4 | `_analysis/m113_v35_c4_package_soak.md`、`m113_review_v35_c4.md`、`_analysis/soak_v35/` | 便携 zip 43,038,909B/SHA e4f99069…（C4 历史）；soak 30/90/300s PASS；678 tests；M1–M3 闭环 |
| A | `_analysis/m107_phase_a_scout.md`、`m114_phase_a_results.md`、`_analysis/phase_a/` | E1/E2/E3 全负；只读不可解锁、止损；资产不变 |
| D | `_analysis/m115_phase_d_engineering.md`、`m116_review_v35_d.md` | 版本 35.0.0/doc_guard/collect_receipts/ci_local/release_check/索引/清单；最终 HEAD 1a2db2d gate 684/370.46s；reviewer Addendum-2 0 Blocker/0 剩余 Major |
| post-D | `_analysis/m117_post_d_hardening_soak.md`、`m118_review_v35_e.md`、`_analysis/soak_v35/ui_soak_{900,compact125_120}.*` | 工具加固/900s 四窗 PASS/compact125 四窗可见界 PASS（CUA+DWM 全在1366×728；raw=false 如实）；便携重建 zip 43,053,315B/SHA 491efc72…；隔离解包通过；684 tests；7f5f9a2 gate 684/358.26s；reviewer-e Addendum-2 0 Blocker/0 剩余 Major（M1/M2 闭环）；9f40621 docs/注记 + clean-clone 全过；不发布 |
| post-RC | `_analysis/m119_post_rc_extended_validation.md`、`m120_e4_service_table_reads.md`、`m121_post_rc_final_soak_c3_retry.md`、`m122_compact125_1800_soak.md`、`m123_forest3600_soak.md`、`_analysis/soak_v35/ui_soak_{1800,forest600,3600,compact125_1800,forest3600}.*`、`_analysis/phase_a/e4_*`、`_analysis/m121_c3_retry.log` | full CI 实跑 PASS 516.3s（9步 rc0）；1800s 四窗 PASS；forest 600s PASS；**3600s 四窗 PASS**（m121：auto720/720；WS197.00→197.87/最高198.48MiB；Private最高168.77MiB；句柄回落540平台；exit0）；E4-lite 读表 watch；C3 重试仍未验（前台已到；模拟点击不达Tk；系统输入审批30s超时未执行；未绕过）；compact125 1800s 四窗 soak PASS（m122：360采样/auto360/360；可见界稳定在sim1366×728；raw=false如实；WS最高195.00MiB；句柄487–493；exit0）；forest3600 四窗 auto soak PASS（m123：720采样/auto720/720；WS192.86→194.61/最高194.77MiB；Private最高167.26MiB；句柄487–499平台；exit0）；684 tests；不外推/不发布 |

## 3. 文档/截图/证据位置

- 截图：`docs/images/k3ii-v35-menu-*.png`（B P2 页面）；`docs/images/k3ii-v35-c2-{full-main,full-controls,compact-1366x728-s125}.png`；`docs/images/k3ii-v35-c4-portable-compact-s125.png`。均为宿主演示/显式模拟标注；不冒充真机/固件像素。
- 便携本地 ignored 产物：`_analysis/refs/portable_v35/`；Soak 数据（入库）：`_analysis/soak_v35/ui_soak_{30,90,300}.{json,csv,log}` + 首轮 hash-only 历史 `ui_soak_30_initial_metric.*`。
- Phase A 脚本/输出：`_analysis/phase_a/`；本地 gate/clean-clone 原始日志在 `_analysis/`（其中大量为本地运行产物；clean-clone 复现由 `tools/ci_local.py`/收据工具完成）。

## 4. 历史快照索引（只读；不复写）

- v34 系列：[v34.2 修复](PENTAX-K3II-修复-v34.2-2026-12-19.md)、[v34.1 修复](PENTAX-K3II-修复-v34.1-2026-12-19.md)、[v34.0 入口](PENTAX-K3II-当前入口-v34.0-2026-12-19.md)、[v34.0 收口](PENTAX-K3II-收口-v34.0-2026-12-19.md)。
- 早期多轮验收/方向/缺失项：[v24–v33 最终验收](PENTAX-K3II-最终验收-v24-v33-2026-12-19.md)、[缺失项总表](PENTAX-K3II-缺失项总表-2026-12-05.md)、[审计文档 2026-12-17](PENTAX-K3II-审计文档-2026-12-17.md)、[方向评估 v9.0](PENTAX-K3II-方向评估-v9.0-2026-12-06.md)。
- 更早日志/阶段报告按文件名保留在 `docs/` 与 `_analysis/`；不作为当前交付判据；发现与当前入口冲突时以当前入口+最新收据为准。
- 发布状态：**未发布、未签名、未打 tag、无 remote**；便携 zip/目录为本地 ignored 评估产物，不随仓库分发；公开发布需另行批准并满足发布前清单未勾选项。
