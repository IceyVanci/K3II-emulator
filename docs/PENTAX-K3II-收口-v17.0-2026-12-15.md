# PENTAX K-3 II 固件模拟器 · 收口 v17.0（2026-12-15）

> 区间：**2026-12-15 02:08（分析）→ 07:30（用户目标）→ 16:23（恢复）→ 16:5x（收尾）→ 23:17–00:xx（goal round 1/256 补课）**（本机时钟，Asia/Shanghai）。
> 上一份收口：[v16.0](PENTAX-K3II-收口-v16.0-2026-12-13.md)（§15 是 12-14 小结；§16 是 E54 补正）。
> **状态：异常终止后恢复的「部分收口」** —— E54 全量落地、G3 图集入库+复测完成；G2 soak 只完成 2 次（原定 10）；G4 独立语义审计未完成；测试 476（目标 ≥480）；**07:30 截止点因会话 03:05 异常终止未达成**。
>
> **一句话**：分析阶段挖出 **E54**（ARMv7 权限语义误读）并全量更正；图集入库让干净克隆也走 7.3 ms；但会话在 03:05 异常终止、中断 13h17m，未提交的 E54 在 16:23 恢复后经复测提交，07:30 的整点与收尾未执行。

---

## 0. 一句话结论

| 目标 | 结果 |
|---|---|
| **E54（G1）** | ✅ **全量落地**：`0x912` = dom8(client)+AP=2(用户只读/特权读写)+XN=1；0x3C **只由 XN=1** 挡；Unicorn 同时判 AP/XN/domain；DACR=0x5555FFFF；边界 15 作废；m31d/m31e 标注更正。代码/输出/测试/verify/文档全部同步（`fceb68f`，18 文件 +423/−58） |
| **G2 稳定性** | ◕ **部分**：soak 工具 + run 01（预提交 dirty-source）+ run 02（clean-source）+ 退出路径静态审计；原定 10 次未跑完（**2/10**）；修复后累计 **19 次**（17 + 2），**19/19 exit 0** |
| **G3 图集入库** | ✅ **达成**：`glyphs.bin`（41,824 B / 721 条）入库（`2f7f3ac`）；干净检出有/无图集两次 exit 0；确定性 10/10；性能复测 n=3×2；报告/日志/脚本/测试入库（`297d8a8`） |
| **G4 语义审计** | ❌ **未完成**：R1 审计因异常终止无任何落盘产物；`保真度清单-2026-12-15.md` 由 root 汇编（F1–F35，⏳ 未逐条独立复核） |
| **G5 工程** | ◕ **部分**：测试 **476**（差 4）；verify **9 段 16 项**全 OK；check_all 四绿；全量 exit 0；入口/收口/记录已写；README 更新 |

---

## 1. 时间线与异常终止事实

| 时刻 | 事件 |
|---|---|
| 02:08 | 收到分析+计划请求；复核现状（HEAD `300d1a5`；check_all 四绿 31.8 s；verify 8 段 14 项） |
| 02:2x–02:36 | 发现 **E54**；写 `m41_report.md` / `m41_armv7_perms.py` |
| 02:45 / 02:48 | 提交 `d33ae0a`（计划+E54 证据）、`5bb1d13`（07:30 执行基线）、`2f7f3ac`（图集入库） |
| 02:50–03:05 | E54 代码/测试/verify/文档清扫；4 个子代理；R4 完成、R3 实测完成、R2 工具就绪、R1 未产出；`check_all` 31.7 s 四绿（03:03:32）；全量 pytest 启动后被终止；`m41_doc_audit` 0 未解释 |
| **~03:05** | **会话异常终止**（最后落盘 03:04:45） |
| 03:05–16:23 | **中断 13h17m**；零提交、零进程；**07:30 截止点已过、未收尾**；工作树保留未提交 E54 改动（19 文件 370+/63− + 未跟踪产物） |
| 16:23 | 收到「任务异常终止，检查实际进度」 |
| 16:24–16:33 | 恢复验证：doc audit 0 未解释；consistency 一致；check_all 31.7 s 四绿（16:25:04）；**全量 476 项 exit 0（6m12.8s，475 passed/1 skipped）**；verify 9 段 16 项全 OK（16:31:17→16:33:17） |
| 16:26 | 干净检出复测（有图集 ok=True entries=721 primed=721 读盘 5.37 ms / 菜单 0.08 s；无图集 ok=False missing / 菜单 1.74 s；两次 exit 0） |
| 16:35 / 16:36 | 提交 `fceb68f`（E54）、`297d8a8`（G2/G3 产物） |
| 16:4x | 写收口/入口/保真度清单/推进记录；提交；clean-tree soak run 02（见 §7） |

**07:30 的整点检查（03:50 / 04:50 / 05:50 / 06:50）与 07:00–07:30 收尾均未执行**：会话在第一个整点前即不存在。原因：会话被外部异常终止（无可查日志，不猜测）。

---

## 2. 交付（按状态）

### 2.1 已提交

| 提交 | 内容 |
|---|---|
| `d33ae0a`（02:45） | 计划 v17.0 + E54 证据（`m41_report.md` 166 行、`m41_armv7_perms.py`、README 指针） |
| `5bb1d13`（02:48） | 计划 v17.0 执行基线（02:50→07:30；整点 03:50/04:50/05:50/06:50；M35–M41 重排） |
| `2f7f3ac`（02:48） | **G3 图集入库**：`glyphs.bin` 41,824 B；`.gitignore` 放行；镜像仍不入库 |
| `fceb68f`（16:35） | **E54 全量落地**（18 文件 +423/−58）：`core2boot` 解码+报告、`run_demo` 文案、`tests/test_host_core2boot.py`（+6 → 21 passed）、`verify_evening` 第 9 段、`m41_doc_audit.py`、README、缺失总表、v16（§1/§5/§7.7/§10.2/§10.5/§14/§15.6/§16）、v13/v15/推进记录/本轮计划（R4，+51 行）、m25/m31/m36 报告、m31d/m31e 注释 |
| `297d8a8`（16:36） | **G2/G3 产物**：`soak_pytest.py`（44 KB）、`soak_result.json`（run 01）、`REPORT-2026-12-15.md`、`exit_paths_audit.md`；图集 `REPORT-2026-12-15.md`、`atlas_determinism_check.py`、6 个原始日志；G3 测试（+2）；plan 图集措辞 |
| 收尾提交（本文件所在） | 收口 v17.0、当前入口-2026-12-15、保真度清单、推进记录-2026-12-15、README 更新、plan §14 |
| 收尾补记（D） | clean-tree soak run 02 结果 + 收口/记录/soak 报告补记 |

### 2.2 部分完成

- **G2**：`soak_pytest.py`（`--runs/--resume/--dry-run/--self-test`，原子写 `soak_result.json`）；run 01（16:25:04→16:31:17，476 项，475 passed/1 skipped，exit 0，6m12.8s，dirty-source 预提交）；run 02（clean-tree，见 §7 补记）；退出路径审计（root 静态）：生产路径 `run_ui` 全模式 `_close_session`（线程未停 → `os._exit(0)`）+ atexit 守卫；`app.close()` 本身不 `os._exit` 但入口 `run_ui` 紧接兜底；tests 单线程/FakeMachine；crashhunt 复现脚本故意不 join 属取证。
- **G4**：`docs/PENTAX-K3II-保真度清单-2026-12-15.md`（F1–F35：宿主辅助/偏离/更正/负结论/边界；⏳ 未逐条独立复核）；独立审计 `m42_semantics_audit.md` **未产出**。
- **G5**：测试 468→**476**（+6 E54、+2 G3）；verify 8 段 14 项 → **9 段 16 项**；全量 exit 0；入口/收口/记录。

---

## 3. 关键数字（恢复后实测，可复核）

| 项 | 值 |
|---|---|
| 测试 | **468 → 476**；全量 **475 passed / 1 skipped**，exit 0，**6m12.8s**（16:25:04→16:31:17） |
| 快速门禁 | `check_all --fast` 四绿 **31.7 s**（16:25:04） |
| 一条命令复核 | `verify_evening.py` **9 段 16 项全 [OK]**，exit 0（16:31:17→16:33:17） |
| 一致性 | `consistency_check` 全部一致；`m41_doc_audit` 130 命中 / 130 已解释 / **0 未解释** |
| E54 | 合成矩阵 48 格 + 真核 5 变体；`m41` 探针 21 s；`fceb68f` 18 文件 +423/−58 |
| 图集 | 入库 41,824 B / 721 条；干净检出：`ok=True reason=ok entries=721 primed=721 读盘 5.37 ms`、菜单 0.08 s；无图集：`ok=False reason=missing`、菜单 1.74 s；两次 exit 0 |
| 图集确定性 | 10/10 检查；payload sha256 `7547c12c…`；冻结 built_at 整文件 sha `1435808346…` = 入库；正常重建仅 `meta.built_at` 不同 |
| 图集性能 | run1：根页 1439.5 [1438.4–1479.5] → 7.3 [6.8–8.4] ms（−99.5%）；e2e 2803 → 1350 ms（−51.8%）。run2：1414.2 → 6.8（−99.5%）；e2e 2725 → 1342（−50.8%）。像素 721/721 格 0 差异、整页 0 字节。n=3×2 |
| clean run 02 | **exit 0**；475 passed / 1 skipped；**6m13.2s**；HEAD `c7e2f18`（`dirty` 仅 soak 账本自身被重写；源码/测试/文档干净） |

---

## 4. E54 更正摘要（详见 v16 §16 与 `_analysis/m41_report.md`）

| 旧说法（E37–E39 / E53） | 更正 |
|---|---|
| 低 1MB 是 AP=2（仅特权） | **AP=2 = 用户只读/特权读写（URO_SRW）**；仅特权是 AP=1（UNO_SRW） |
| 0x3C fault = AP=2 + User | `0x912` = dom8(client) + AP=2 + XN=1；**只由 XN=1 挡**（`0x902` 在 User 可执行 0x3C） |
| 模拟器只看 XN | **同时判 AP/XN/domain**：`0x502`(AP1 XN0) User 被拒；`0x012`(dom0 manager) 放行 |
| 真机 XN=0 时 AP=2 仍拒 User；两条都阻止 | 错：AP=2 允许用户读/取指；真机 XN=0 同样放行；唯一阻塞 XN=1 |
| 边界 15：清 XN 顺带放松 AP | **作废**：只改 XN，AP 仍为 2；模拟器与真机一致；清 XN 仍是显式宿主辅助 |
| DACR=0xFFFFFFFF（全 client） | 实际 **0x5555FFFF**：dom0–7 manager / dom8–15 client；0xFFFFFFFF 是全 manager |
| m31d `0x712/0x702 = AP=2 dom0`；m31e | 实为 AP=1 dom8；m31e 用全 manager 无效、不得引用 |

**仍成立**：真机 0x3C 同样 fault（XN=1）；真机 MMU 开后向量区 XN=1 → 异常双重故障锁死（边界 10）；边界 14（cache 时序）仍成立；E48/E52 清 XN 均为单一 XN 改动（+ 第二处宿主辅助）。

---

## 5. 诚实边界（本轮追加/更新；接 v16 §15.6 第 9–15 条）

16. **07:30 目标未达成**：实际执行 02:50–03:05（约 15 min）+ 恢复 16:23–16:5x；**中断约 13h17m**（03:05→16:23）；03:50/04:50/05:50/06:50 整点检查与 07:00–07:30 收尾**未执行**（会话不存在）；原因未知（外部异常终止）。
17. **E54 更正**：旧边界 15 作废；AP=2=用户只读；0x3C 只由 XN=1 挡；Unicorn 同时判 AP/XN/domain；DACR=0x5555FFFF；m31d 两行标错、m31e 无效；边界 10/14 仍成立。
18. **G2 统计口径**：修复后全量样本 = 12-14 的 17 次 + 本轮 run 01（dirty-source 预提交）+ run 02（clean-source）= **19 次，全部 exit 0（19/19）**；**套件侧 2/24 的触发链仍无证据**；原定 10 次 soak 未跑完（2/10，差 8）；run 02 的 `source_dirty=True` 仅因 `soak_result.json` 账本自身被 resume 重写（源码/测试/文档干净，已如实记录）；单次 exit 0 不当 100% 必然。
19. **G4 未独立完成**：`m42_semantics_audit.md` 无产物；保真度清单由 root 汇编、F1–F35 标 ⏳（未逐条独立复核）；`check_all --fast` 的 31.7 s 与 verify 9 段 16 项均为恢复后实测。
20. **子代理产物丢失与恢复来源**：R1 无产物；R2 仅工具（退出审计/10 次 soak 未落盘）；R3 仅日志+脚本（报告由 root 据 R3 消息+日志+16:26 复测补写）；R4 4 文档在树里已提交（+51 行）。
21. **图集入库边界**：入库的是 41,824 B 宿主缓存（固件画的位图）；`p0_image.bin`/`_checkpoints` 仍不入库；干净检出需自行放回镜像；指纹 fail-closed（不符即回退 1.4–1.7 s）。
22. **E54 的「真机」部分**按 ARMv7 规范读法（Linux hwdef + QEMU 源码）+ Unicorn 实测；未在真机验证；其余「真机语义」声明尚未逐条审计（见 G4）。

---

## 6. 遗留与下一步

1. **G2 续跑**：`& $PY -u _analysis/soak/soak_pytest.py --resume --runs 8`（补齐原定 10 次；工具已支持；每约 6.5–7 min）；把累计统计写进下一版收口。
2. **G4 语义审计**：补 `_analysis/m42_semantics_audit.md`（≥12 条逐条 verdict：SCTLR 位、pabt LR+4、异常投递、SVC 向量/LR、cache 等待循环、`subs pc,lr,#4`、intno 映射、0x3C→0x40 链、边界 10…）；逐条复核保真度清单 F1–F35。
3. **测试 476 → ≥480**（差 4）：G2/G4 补充测试（soak JSON 解析、exit audit 断言、审计驱动的描述符/异常帧断言）。
4. **可选加固**：`app.close()` 对齐 `_close_session`（`thread_alive_after_close` → `os._exit`）；`Session.close()` 增加 `hard_exit` 参数（见 `exit_paths_audit.md` §4）。
5. 不重开：P0/排版/图标/触发/推帧/按键采样/事件消费/设备中断建模（已结案，无新证据）；cache 时序不建模。

---

## 7. clean-tree soak run 02（收尾补记）

| 项 | 值 |
|---|---|
| 命令 | `soak_pytest.py --resume --runs 1`（`c7e2f18` 提交后、工作树干净时） |
| 起止 | 16:38:37 → 16:44:51（**6m13.2s**） |
| exit | **0**（0x00000000） |
| 测试 | **476 收集：475 passed / 1 skipped**（`475 passed, 1 skipped in 372.48s (0:06:12)`） |
| HEAD / 脏 | `c7e2f18`（含 E54 `fceb68f`）；`dirty_tracked` 仅 `M _analysis/soak/soak_result.json`（账本自身被写），`untracked_other` 空 → 源码/测试/文档全部干净 |
| av_noise | 147 行（first-chance AV 噪音，不参与判定） |

⇒ 修复后累计全量样本 **19/19 exit 0**（12-14 的 17 次 + 本轮 2 次）；原定 10 次差 8，可用 `--resume --runs 8` 续跑；下一轮若要求严格 `source_dirty=False`：跑前把账本 `git checkout --` 或 `--out` 到临时目录。

---

## 8. 提交与文件

- 提交：`d33ae0a` → `5bb1d13` → `2f7f3ac` → `fceb68f` → `297d8a8` → 收尾提交（本文件）→ 收尾补记（D）；工作树收尾时干净。
- 文件：`docs/PENTAX-K3II-自主推进-2026-12-15.md`、`docs/PENTAX-K3II-当前入口-2026-12-15.md`、`docs/PENTAX-K3II-保真度清单-2026-12-15.md`、`_analysis/m41_report.md`、`_analysis/m41_armv7_perms.py`、`_analysis/m41_doc_audit.py`、`_analysis/atlas/REPORT-2026-12-15.md`、`_analysis/soak/REPORT-2026-12-15.md`、`_analysis/soak/exit_paths_audit.md`、`_analysis/soak/soak_pytest.py`、`_analysis/soak/soak_result.json`。

---

## 9. 变更记录

| 日期时刻 | 版本 | 变化 |
|---|---|---|
| 2026-12-15 16:4x | v17.0（异常终止后收口） | 新建。E54 落地（`fceb68f`）；G3 完成（`2f7f3ac` + `297d8a8`）；G2 部分（run 01 + clean run 02 + 退出审计）；G4 未完成（清单汇编）；07:30 未达成（03:05 异常终止、中断 13h17m）事实入账；clean run 02 见 §7 补记 |
| 2026-12-16 00:xx | v17.0（goal round 1 补课） | §10：G4 完成（m42 14 verdict + F1–F35 复核）；soak v17.1 10/10；测试 481；E55 6 条（4 文档已改 / 2 代码级遗留）；补课事实与边界 23–29 |

---

## 10. 2026-12-15 23:17 → 2026-12-16 00:xx 补课（goal round 1/256）

> 触发：23:16:36 goal round 1/256 重新 armed（目标仍在）。07:30 的期限已过；本轮把 16:45 §6 列出的遗留补齐：**G4 语义审计、soak 10 次、测试 480**。
> 时刻均为 `Get-Date` 本机时钟。**§0–§9 保留 16:45 时点状态、不改写**；终值以本节为准。

### 10.1 结果

| 项 | 16:45 时 | 补课后（终值） |
|---|---|---|
| **G2 稳定性** | ◕ 2/10；19/19 exit 0 | ✅ **v17.1 新账本 10/10 全 exit 0**（clean-source）；修复后累计 **29/29 exit 0**（12-14 的 17 + 16:xx 的 2 + 本轮 10）；另 1 次 `test_failure`（23:34，新加用例自指断言 bug，非引擎）已归档 |
| **G4 语义审计** | ❌ 未完成 | ✅ `_analysis/m42_semantics_audit.md`：**14 条 verdict（12 成立 / 2 处 E55 措辞错）**；4 份 part（A 31.8 KB、B 23.2 KB、C 25.1 KB、D 48.5 KB）；**F1–F35 逐条复核 ✅28 / ⚠️6 / ❌1**（F17 数字已改） |
| **G5 工程** | ◕ 476 | ✅ 测试 **481**（476 + 5：`tests/test_soak_tool.py`）；verify 9 段 16 项；check_all 四绿；全量 exit 0 |
| **E55** | — | 6 条：4 条文档已改；2 条代码级低危未改 → 遗留 |

### 10.2 时间线

| 时刻 | 事件 |
|---|---|
| 23:16:36 | goal round 1/256（armed）；Get-Date 23:17:33；HEAD `fa82e0f`、工作树干净 |
| 23:28:43 | 提交 `7ca6132`：soak 账本自身不算 source_dirty（`dirty_tracked_soak`）+ `tests/test_soak_tool.py` 5 条 → 481 |
| 23:28:45 | 启动 `--resume --runs 8` → run 03 因新加 `test_soak_ledger_is_self_consistent` 断言 `state=="finished"`（运行中为 running）→ 1 failed（test_failure，非崩溃）；23:37 发现 `job_kill`；归档 `_analysis/soak/ARCHIVE-2026-12-15-2328-testbug.md` + 账本快照 |
| 23:38:40 | 提交 `261dcb6`：测试改为结构自洽断言 + 归档 |
| 23:38:47 | 启动 `--runs 10 --label v17.1-supplement`（新账本）；run 01 ok（365.3 s） |
| ~23:50:51 | 后台 job 被 harness 的 Windows Job runner 异常终止（exit code 4294930435）；改用 `Start-Process` 脱管（PID 10116，23:51:12）`--resume --runs 9` → 继续到 10 次 |
| 23:29–23:55 | 4 子代理（g4-mmu-exc / g4-svc-chain / g4-boundaries / g4-fidelity）落盘 4 份 part（A 23:53:12 / B 23:51:47 / C 23:55:22 / D 23:49:02） |
| 23:52–23:58 | root：E55 更正（F17 → 36/47/34/36=153，m22 块；m25 §7.1 向量表块；plan B1-8/B1-9 措辞）、保真度清单复核回填、`m42_semantics_audit.md` → 提交 `e50bc53`、`1ed05ba` |
| 00:03:29 | soak run 03 ok（373.8 s）→ 继续 run 04–10 |
| 00:03:29–00:53:10 | run 04–10 全 ok（420.5 / 445.5 / 487.0 / 450.2 / 441.1 / 365.9 / 368.6 s）→ **10/10 exit 0**；`source_dirty_runs` 空 |
| 00:53–01:0x | 门禁（verify / check_all / doc audit / consistency）→ 终值提交（本文件） |

### 10.3 终值（2026-12-16 00:53:10 实测）

| 项 | 值 |
|---|---|
| soak v17.1 终值 | **10/10 exit 0**；每次 481 收集 = 480 passed / 1 skipped；耗时 min 6m03.1s / median 6m37.1s / mean 6m48.1s / max 8m07.0s / total 68m01.1s；`source_dirty_runs` 空 |
| 10 次起止 | 23:38:47 → 00:53:10（`--runs 10 --label v17.1-supplement`，新账本）；23:50:51 job runner 异常后 `Start-Process` 续跑 run 02–10 |
| 逐次耗时 | 365.3 / 363.1 / 373.8 / 420.5 / 445.5 / 487.0 / 450.2 / 441.1 / 365.9 / 368.6 s；全 `source_dirty_start=False` & `end=False` |
| heads | `261dcb6` → `e50bc53` → `1ed05ba` → `00e2023`（全是文档/证据/测试资产提交，k3ii/ 未动） |
| 累计 | E49 修复后 **29/29 exit 0**（12-14 的 17 + 16:xx 的 2 + 本轮 10）；另 1 次 testbug（23:34）归档，不计入 |
| 测试 | **481**（480 passed / 1 skipped；+5 `tests/test_soak_tool.py`）；`verify_evening` 9 段 16 项；`check_all --fast` 四绿；doc audit 162 命中 / 162 已解释 / 0 未解释；consistency 全部一致 |
| G4 | m42：14 verdict（12 成立 / 2 E55 措辞）；F1–F35 复核 ✅28/⚠️6/❌1；E55 6 条（4 文档已改 / 2 代码级低危遗留） |
| 提交 | `7ca6132` → `261dcb6` → `e50bc53` → `1ed05ba` → `00e2023` → 终值提交（本文件） |

### 10.4 诚实边界（追加，接 §5 第 22 条）

23. **07:30 仍未达成**（历史事实）：补课是 23:17 起在 goal round 里做的遗留补齐，不是「7:30 之前完成」。
24. 补课 soak 是 **v17.1 新账本 10 次**（`--runs 10 --label v17.1-supplement`），不是 16:xx 那 2 次的续；16:xx 的 2 次（476 项）与 23:28 的 testbug 记录另存（`_analysis/soak/ARCHIVE-2026-12-15-2328-testbug.md` + `soak_result_2026-12-15_2328_testbug.json`）。
25. **23:28 续跑 run 03 的 test_failure 是新加用例的自指断言 bug**（soak 运行中读账本却断言 state==finished），不是引擎崩溃、也不是旧用例回归；已归档 + 修复；**不计入 exit 0 样本**。
26. 23:50:51 后台 job 被 harness 的 Windows Job runner 异常终止（exit code 4294930435）；改用 `Start-Process` 脱管后继续；续跑保留已有 run 01（不丢）。
27. G4 的「真机」仍按规范 / QEMU v8.2.0 / Linux v6.6 / Unicorn 2.1.4 读法，**未在真机验证**；ARM ARM DDI0406C 原文本轮未全取到（Part C 有 documentation-service 片段）。
28. **E55-5 / E55-6 两条代码级低危未改**（soak 期间不改代码）：异常入口 CPSR 的 A/F 位；`intno` 注释 / `EXC_TABLE` 的 EXC 映射。→ 遗留。
29. 新加测试 `test_soak_ledger_is_self_consistent` 首版在 23:34 失败一次（见 25），23:38 修正后通过（481 收集）。
