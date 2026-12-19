# m101 · v24–v33 最终验收证据（内部摘要）

- 生成时 2026-12-19 06:0x；随 11:30 收尾补记。
- v33.0 gate：620 passed / 345.68 s；pytest 346.3 / verify_all 19.2 / verify_lv 10.5 / consistency 0.7；四项 376.7 s；AV 148；exit0；`m100_gate_full_620.txt`。
- v33 clean-clone：zip 8,984,226 B；初始 4002=tracked 4000+2；collect620（1.45 s）；selfcheck OK；focused130（5.7 s）；fast30.2 s（30.1 s；19.3/10.1/0.7）；demo0（10.8 s）；`m100_clean_clone_v33_final.txt` / `.md`。
- v33 verify/selfcheck/demo exit0；日志 `m100_*`。
- 综合旅程 smoke：`_analysis/m101_final_journey_smoke.txt`；脚本 `_analysis/refs/v34_final_journey_smoke.py`；摘要见 `docs/PENTAX-K3II-最终验收-v24-v33-2026-12-19.md` §3.1。
- 90 s soak：pid21660 内存 200.70MB→200.72MB，CPU 2.89→11.31s，四窗 bounds 一致；截图 `docs/images/k3ii-v33-forest-soak-90s.png` sha `57DC0F20…51B8`。
- 独立复核：m97 review v30（1 Major/4 Minor）；m99 addendum（2 Minor）；m101 final review v33（最终复核通过（无 Blocker/Major/Minor；2 Nit 已在收尾修订处理：F9 desc 补 forest；v33 门禁占位已填））。
- 文档门禁（最后复跑）：doc audit 162/162/0；consistency 全部一致（06:18 复跑）。

- 收尾修订 HEAD `62c3977` 复跑 gate：620 passed / 346.98 s（pytest 347.6）；verify_all 19.3、verify_lv 10.2、consistency 0.7；四项 377.6 s；AV 148；exit0；`m101_gate_full_620.txt`。
- 收尾后 verify_evening exit 0（06:17:44）；selfcheck exit 0（06:17:47）；demo exit 0（06:17:58）；日志 `m101_verify_evening.txt`/`m101_selfcheck.txt`/`m101_demo_fast.txt`。
- 最终 clean-clone HEAD `ae065df`：zip 9,134,740 B；初始 4007=tracked4005+2；collect620（1.35 s）；selfcheck OK；focused130（5.6 s）；fast30.4 s（30.3 s；19.2/10.4/0.7）；demo0（10.7 s）；`m101_clean_clone_final.txt` / `.md`。
- 追加 300s real soak（06:21:05–06:25:55）：四窗 bounds 同 90s；pid29584 WorkingSet 201,670,656→201,535,488 B；CPU 3.08→32.59s；截图 `k3ii-v33-forest-soak-300s.png` sha `E9732F51…7F5D`。
- 稳定复跑 gate（HEAD 2772692，06:55:16–07:01:30）：620 passed / 343.32 s（pytest 343.9）；verify_all 19.0、verify_lv 10.3、consistency 0.7；四项 373.9 s；AV 148；exit0；`m101_gate_repeat_620.txt`。
- 最终 HEAD `4cb8ecb` 08:04 再验：verify_evening/selfcheck/demo exit0（`*_final` logs）；QA 清单 `m101_final_check.txt` 全 OK（clean tree/collect620/3 gate 日志/sha/占位）。
- 收口前最终 gate（HEAD 9a4c8fd，09:50:33–09:56:46）：620 passed / 341.52 s（pytest 342.1）；verify_all 19.2、verify_lv 10.2、consistency 0.7；四项 372.2 s；AV148；exit0；`m101_gate_final_620.txt`。
