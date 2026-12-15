# PENTAX K-3 II 固件模拟器 · 自主长程计划 v17.0（2026-12-15）

> 分析起点：**2026-12-15 02:08**（本机 `Get-Date`，非对话估算）；计划落盘 **02:45**；
> **执行窗口（用户 goal，02:47 确认）：2026-12-15 02:50 → 07:30**（4 小时 40 分；到 07:30 收尾，**不许提前停**）。
> 每小时分析/总结/方向复确认：**03:50 / 04:50 / 05:50 / 06:50**（按实际经过的小时）；**收尾 07:00–07:30**。
> 原 03:00→09:00 的 M35–M41 时间已按 07:30 截止重排（§6）；若用户再改截止时刻，以用户为准，只重排时间不换目标。
> 上一份计划：[v16.0](PENTAX-K3II-自主长程计划-v16.0-2026-12-13.md)（12-13 17:00→12-14 07:00）与 [本轮计划 2026-12-14](PENTAX-K3II-本轮计划-2026-12-14.md)；
> 最新收口：[v16.0](PENTAX-K3II-收口-v16.0-2026-12-13.md)（§15 是 12-14 本轮小结；§0/§7/§9 是总状态）。
>
> **一句话**：这一轮**不重开已结案的逆向问题**；把「真机语义」当成一等公民来审计（分析阶段已经抓到一处硬错 **E54**），
> 并把稳定性与交付从「有结论」推进到「**有统计、有清单、干净克隆即用**」。

**读法**：只看结论读 §0；要判断方向对不对读 §2–§3；要照着做读 §5–§7；要看哪里不能吹读 §9–§11。

---

## 0. 一页纸

| 问题 | 答案 |
|---|---|
| 现在在哪 | 三目标：固件运行 ✅ / 屏幕显示 ◕ / 按键映射 ◕；**468 项测试**；工作树干净（HEAD `300d1a5`）；`check_all --fast` 四绿 31.8 s（02:32:55）；`verify_evening` 8 段 14 项全 OK（02:34:32） |
| 这次分析发现什么 | **E54**：E37–E39 / E53 把 ARMv7 的 **AP=2 误读成「仅特权」**（实为「用户只读/特权读写」）；0x3C 取指**只由 XN=1** 挡；Unicorn/模拟器**同时判 AP 与 XN**（AP=1 在 User 下被拒）；「真机两条都阻止」「只看 XN」「边界 15」全部作废；固件 DACR 实为 **0x5555FFFF**（dom0–7 manager / dom8–15 client），不是 `0xFFFFFFFF`。详见 [_analysis/m41_report.md](../_analysis/m41_report.md) |
| 这次要解决什么 | ① **E54 全量落地**（代码/输出/测试/文档同步 + grep 审计 + verify 步骤）② **真机语义审计 + 保真度清单**（把"真机"当一等公民逐条核对）③ **稳定性实证**（soak 10 次全量 + 退出路径审计；把套件侧 2/24 从"未知"变"统计口径 + 机制清单"）④ **图集入库 + 干净克隆即用 + 性能复测** ⑤ 测试/复核/收口 |
| 怎么算完成 | G1–G5（§4）。E54 是确定性更正，不设"允许失败"；其余允许以「统计结论/明确边界」收场，但**不许用"没查清"收场** |
| 怎么防跑偏 | 每个任务先写可判定判据；单任务 90 分钟止损（§10）；每小时复合确认（§9）；写完结论回头 grep 一遍有没有把旧错话再抄一遍 |
| 什么时候停 | **只在 2026-12-15 07:30 停**（用户指定；不许提前停）；提前完成就转加固（测试/文档/清单/复测），不空转 |

---

## 1. 现状复核（2026-12-15 02:32–02:35 实测，本机时钟）

| 项 | 值 | 出处 |
|---|---|---|
| HEAD | `300d1a5`（12-14 13:19:5x 收尾补提交号） | `git log --oneline -3` |
| 工作树 | 空（分析产物新增前） | `git status --porcelain` |
| 快速门禁 | `check_all --fast` **四项全绿 31.8 s**（exit 0） | 02:32:23 → 02:32:55 |
| 一条命令复核 | `verify_evening.py` **8 段 14 项全 [OK]**（exit 0） | 02:32:5x → 02:34:32 |
| 测试 | **468 项**（467 passed / 1 skipped）；全量最近一次实测 exit 0：**12-14 13:10:38 → 13:17:05（6m27s）**；本次分析**未重跑全量**（首小时/soak 会重跑） | 收口 v16 §15.4 + 推进记录 §32.2 |
| 冻结基线 | 3,539,094 / 1,247 / 37 / 0 / `Root`（未动） | `check_all` 严格基线 19.2 s |
| 图集 | `_analysis/atlas/glyphs.bin`（41,824 B，721 条）**存在但被 `.gitignore` 的 `*.bin` 挡住**（不在 git） | `git ls-files _analysis/atlas` 只有 4 个 py/md |
| 解释器 | 系统 **Python 3.13.12**：`C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe`（unicorn 2.1.4 / pytest 9.0.2 / capstone 5.0.7 / Pillow 12.3）；DSH python 3.12 跑不了 | README 第 1 条 |
| 分析产物 | `_analysis/m41_armv7_perms.py`（21 s 跑完 A+B）、`_analysis/m41_report.md` | 02:33–02:5x 新增；随本计划一起提交 |

### 1.1 上轮结束方式（影响节奏）

- 12-14 本轮 03:14:46 起跑、目标 07:00；会话在 06:18 后挂起 **约 6h39m**，收尾改为 **12:57 起补做**（13:19:46 / 13:19:5x 两次提交）。
- 12-13 轮也挂起过 10h44m；12-14 凌晨轮挂起 2h。**挂起是本项目的常态风险**：所以本轮每小时至少 1 个提交、结论随时落盘，收尾数字必须重测。

---

## 2. 进度分析：现在到底走到哪了

### 2.1 三目标（本轮不改判）

| 目标 | 状态 | 一句话依据 |
|---|---|---|
| 固件运行 | ✅ | 冻结基线五项未动；严格/诊断/致命/SVC 四条第二核路径都能复现（E47/E48/E52） |
| 屏幕显示 | ◕ | 像素（`draw_string`）/文案（固件文本库原文 63 条 + 回读）/状态（tick `0x403081E0`、按键 `byte5`）是固件的；**排版、触发、推帧、图标是宿主**（均为负结论，E21/E22/E42/E43/E26） |
| 按键映射 | ◕ | 折叠=固件（24/24 矩阵位可寻址、6 键 × 状态位）；**采样=C-Core 段不可达**；事件消费=无消费者（E24/E25） |

### 2.2 已结案 / 明确不做（除非出现新证据，本轮不重开）

P0 第二核卡点（零初始化栈区 + MMU/XN/AP/domain 已判）；116 个服务槽（代码不在镜像）；排版（无排版函数）；图标（无位图表）；触发/推帧（宿主；E42/E43）；事件消费（无消费者）；按键采样（C-Core 不可达）；设备中断建模（成本极高、方向已关）。

### 2.3 上一轮留下的 4 条（本轮怎么处理）

| # | 遗留 | 本轮动作 |
|---|---|---|
| 1 | 套件侧 2/24 崩溃：机制已知（`uc_close` × 活线程）、修复已做（E49）、pytest 本身不启 session；触发链无证据 | **G2 稳定性实证**：soak 10 次全量 + 退出路径审计 + 统计口径；若仍 0 崩 → 写「新代码 N 次 0 崩；触发链未定位」并更新边界 11 |
| 2 | 真机 cache 维护时序未建模（E52） | 不建模（无真机参照）；**G4** 里把「语义等价/时序不等价」写进保真度清单 |
| 3 | 图集不进 git；干净克隆回退慢路径；重建 28 s | **G3 图集入库**（41.8 KB，指纹 fail-closed）+ 干净克隆验证 + 性能复测 |
| 4 | 图集只接了 `FirmwareMenuSource` | 查一遍其它屏幕源是否用固件字形；不用 / 收益小则写入清单（不强行接） |

### 2.4 本次分析的新发现：**E54（ARMv7 权限语义更正）** —— 为什么它改变了本轮方向

| 旧说法（E37–E39 / E53） | 实测（`m41_armv7_perms.py` + Linux hwdef + QEMU `get_phys_addr_v6`） |
|---|---|
| 低端 1MB 是 **AP=2（仅特权）** | **AP=2 = 用户只读 / 特权读写（URO_SRW）**；「仅特权」是 **AP=1**（UNO_SRW） |
| 0x3C 是「AP=2 + User」被拒 | `0x912` = **dom8(client) + AP=2 + XN=1**；0x3C 取指**只被 XN=1 拒绝**（`0x902`=AP2 XN0 → User 模式 0x3C 执行） |
| 模拟器对取指**只看 XN** | **错**：`0x502`（AP=1 XN=0）在 User 模式被拒 → **AP 参与判定**；`0x012`（dom0 manager，AP=0 XN=1）放行 → **domain 也参与** |
| 真机 XN=0 时 AP=2 仍拒 User；**两条都阻止** | **错**：AP=2 允许用户读/取指；真机 XN=0 时同样放行。唯一阻塞是 XN=1 |
| 清 XN 顺带放松 AP → **边界 15** | **作废**：`0x912→0x902` 只改 XN；AP 仍为 2；模拟器与真机一致。清 XN 是单一 XN 改动（仍是显式宿主辅助） |
| DACR=0xFFFFFFFF（全 client） | 实际 **0x5555FFFF**：dom0–7 **manager**、dom8–15 **client**；`0xFFFFFFFF` 是**全 manager**。高段（ITCM/SRAM/ROM/DRAM）= dom0 manager ⇒ XN/AP 被跳过，**MMU 开后 ROM 可执行是符合 ARM 语义的** |

**影响面（同步清单见 §5-A）**：`k3ii/host/core2boot.py`、`run_demo.py`、`tests/test_host_core2boot.py`、`README.md`、当前入口、缺失项总表、收口 v16（§1/§7.7/§10.2/§10.5/§14/§15.6）、推进记录 §31、m25/m31/m36 报告、m31d/m31e 脚本注释。

**这说明了什么（方向判断的根据）**：项目对「固件行为」的证据链已经相当硬（实测 + 计数 + 可复跑），但对「**真机语义**」这一层，过去多是"读起来对就写进结论"；E54 是这一层第一次被真正对照规范/参考实现审计，立刻就抓到一处贯穿 5 份文档的硬错。所以本轮最值钱的不是再挖一个新行为，而是**把这层逐条钉死、并留下可复核的清单**。

---

## 3. 方向判断：为什么选这四条主线、不选别的

| 候选 | 预期收益 | 成本/风险 | 判定 |
|---|---|---|---|
| **A. 语义更正与审计**（E54 落地 + 真机语义审计 + 保真度清单） | 纠正已发布结论里的硬错；防止错误进收口；建立"真机语义"证据标准 | 低–中；有 Linux hwdef / QEMU / Unicorn 实测可判定 | ✅ **主线 1（最高优先）** |
| **B. 稳定性实证**（soak + 退出路径审计） | 把 2/24 从"未知"变"统计口径 + 机制清单"；消除应用侧退出竞态残余 | 中；机器时间可后台；最多 10 次全量（~70–90 min） | ✅ **主线 2** |
| **C. 图集入库 + 干净克隆 + 性能复测** | 干净克隆首访 1602.5 → 7.3 ms 也能拿到；交付物完整 | 低；41.8 KB；指纹 fail-closed | ✅ **主线 3** |
| **D. 测试 / 复核 / 文档 / 收口** | 所有新结论可一条命令复核 | 低 | ✅ 全程 |
| E. 重开 P0 / 排版 / 图标 / 触发 / 推帧 / 按键采样 / 事件消费 | 无新证据下期望低 | 高（多轮已证负结论） | ❌ 不重开 |
| F. 继续压 UI 性能 | 换页 3.8 ms、首访 7.3 ms（图集）已足够；端到端 ~1.4 s 主要在开机 | 收益递减 | ❌ 不做（G3 复测顺带记录） |
| G. 建模真机 cache 维护时序 / 自研 MMU AP 判定 | 无真机参照，无法验收；模拟器已按 ARM 语义判 AP/XN/domain | 高 | ⏸ 只入审计/边界，不建模 |
| H. 更多页面 / 机身 / 观感 | 不改变"谁做的"这一诚实问题 | 中 | ❌ 不做 |
| I. 设备中断建模（解锁自然调度） | 历史已判成本极高、方向关闭 | 极高 | ❌ 不做 |

**一句话**：从"还能挖什么"转向"**已经写下的东西有多可信、交付物在干净环境和长时间运行下有多可信**"。

---

## 4. 目标与完成判据（G1–G5）

| # | 目标 | 完成判据（可核） | 允许的失败形态 |
|---|---|---|---|
| **G1** | **E54 全量落地** | ① `core2boot` 增加 `decode_section()/decode_dacr()`（或等价）并接进 `--core2` 报告；`run_demo --core2/--core2-fatal/--core2-svc-fw` 文案为更正版；② 面向当前读者的文档直接改；历史文档加【E54 更正】块；③ `_analysis/m41_doc_audit.py` grep 审计：错误表述 0 处「未解释命中」；④ 新增 ≥6 测试；⑤ `verify_evening` 增加 E54 步并全 OK；⑥ 全量门禁绿 | 无（确定性更正）。若个别历史文档来不及改 → 必须列为遗留，不许漏 |
| **G2** | **稳定性实证** | ① `_analysis/soak/soak_pytest.py`：新代码全量 pytest **N≥8（目标 10）次**，记录 exit 码/耗时/测试数/是否崩溃；② 报告 `_analysis/soak/REPORT-2026-12-15.md`：新旧口径（旧 2/24 vs 新 17+ 次 + 本轮 N 次）、崩溃时原始输出与处理、为何套件难复现、下一步需要什么（pageheap/procdump/逐文件二分）；③ 退出路径审计表：所有 `EmulatorSession`/`Uc` 使用点（`run_ui.py`、`app.py`、`_dump_canvas.py`、tests、`_analysis` 脚本）是否 close+join 或有 `os._exit` 兜底；残余风险修掉或写进清单 | 0 崩 → 统计结论 + 边界 11 更新（"新代码 X 次 0 崩；套件侧触发链仍未定位"）；有崩 → 保留现场，能修则修，不能修则给 dump/栈 + 复现命令 |
| **G3** | **图集入库 + 干净克隆即用** | ① `.gitignore` 放行 `_analysis/atlas/glyphs.bin` 并提交（41,824 B）；② 干净检出（`git archive` 到临时目录 + 放入 `p0_image.bin`）运行 `run_ui.py --selfcheck` 显示 `字形图集：ok=True reason=ok entries=721 primed=721`；③ 缺失/指纹不符回退测试仍绿；④ 首访/端到端复测 n≥3 并写区间；⑤ README/atlas 报告/入口同步；⑥ `atlas_build.py` 重建确定性保持（m39） | 入库引发任何测试/指纹问题 → 回退入库，写原因，保持现状 |
| **G4** | **真机语义审计 + 保真度清单** | ① `_analysis/m42_semantics_audit.md`：≥12 条「真机/ARM 语义」声明逐条给 verdict（已实测 / 与规范一致（引 Linux hwdef / QEMU 行）/ 推断 / 未验证）+ 出处；② 新发现的错当场修正（E55+）或列入遗留；③ `docs/PENTAX-K3II-保真度清单-2026-12-15.md`：所有宿主辅助、模拟器偏离、未建模时序、负结论、更正（含边界 1–14 重述、边界 15 作废）集中一张表 | 证据不足的条目 → 标【推断】/【未验证】，不许含糊 |
| **G5** | **工程与收口** | ① 测试 **468 → ≥480**（G1 ≥+6；G2/G3/G4 各 +2 左右；实测不足如实写）；② `verify_evening` 9–10 段全 OK；③ `check_all --fast` 四绿；全量 pytest exit 0；`run_demo` 关键模式 exit 0；`run_ui --selfcheck` exit 0；`consistency_check` 一致；④ 文档：`当前入口-2026-12-15`、`收口 v17.0`、`自主推进-2026-12-15`、README 指针；⑤ 工作树干净；每小时 ≥1 提交（`Get-Date` 现算时刻） | 测试数不达标不许谎报；时间不够时保门禁与收口，砍低优项并写清 |

---

## 5. 主线任务与步骤

### A. E54 全量落地（03:00–04:05，最高优先）

**A1. 代码与输出（不改行为，只改解码/文案/注释）**

- `k3ii/host/core2boot.py`：
  - 新增 `decode_section(desc)`（PA / type / AP[1:0] 与名称 `UNO_SRW`/`URO_SRW`/`URW_SRW` / XN / domain / TEX·C·B）与 `decode_dacr(v)`（逐 domain：manager / client / no-access）；
  - 新增常量 `DACR_VALUE = 0x5555FFFF`、`L1_LOW_DESC = 0x00000912`，并在 `--core2` 报告里打印解码行，例如：
    `页表 L1[0]=0x00000912：段 PA=0x00000000 AP=2(URO_SRW 用户只读/特权读写) XN=1 dom=8(client)；DACR=0x5555FFFF(dom0-7 manager, dom8-15 client)`；
  - 更正 `boot()` / `mmu` / `fatal_exec` 的 docstring 与注释：阻塞唯一是 XN=1（client dom8）；AP=2 是用户只读；清 XN 是单一权限位改动；真机同样因 XN=1 fault；MMU 开后低 1MB 向量区 XN=1 ⇒ 真机异常双重故障锁死（边界 10 仍成立）；
  - `fatal_exec` 的 `assists` 文本保持「清 L1[0] 的 XN 位（0x912→0x902）」并注明「不涉及 AP」。
- `run_demo.py`：更新 `--core2` / `--core2-fatal` / `--core2-svc-fw` 及能力对照里的解释文字（不再说"真机 AP=2 也会挡 / 顺带放松 AP"）。
- `tests/test_host_core2boot.py`：更新旧注释（第 173 行）；给 `decode_section` / `decode_dacr` 加测试；如 `--core2` 输出有断言则同步新文案。
- **不**改第二核执行逻辑、**不**改冻结基线、**不**改镜像。

**A2. 文档同步（规则：当前向直接改，历史向加更正块、不改原文）**

| 类别 | 文件 | 动作 |
|---|---|---|
| 当前向（直接改） | `README.md`（46/59/153 等 + 删除 62–65 的重复段） | 改为 E54 正确表述；「图集不进库」留到 G3 一起改或先改 |
| 当前向 | `docs/PENTAX-K3II-缺失项总表-2026-12-05.md`（顶部更新块 + E53 行 + 12-13 更新块里的 AP=2 句） | 直接改 + 加 E54 行 |
| 当前向（新增） | `docs/PENTAX-K3II-当前入口-2026-12-15.md`（07:00 后写） | 全新接手第一读；E54 写进"第二核"一节 |
| 历史向（加【E54 更正】块） | `收口 v16.0`（§1 E37/E38/E39、§7.7 注、§10.2 表、§10.5、§14.2、§14.3、§15.6 第 15 条） | 段落旁加更正块 + 文末/§16 汇总 |
| 历史向 | `收口 v15.0` §7 注、`收口 v13.0` 相关注、`推进记录-2026-12-13` §31（含 §31.6.7）与 §14/§24 旧句 | 加更正指针（可在文件头统一放一条 + 命中处标记） |
| 历史向 | `本轮计划-2026-12-14` §5 第 11 行 | 加更正块 |
| 历史向 | `_analysis/m25_core1_report.md` §6.1（DACR）、§6.2 表、§6.3、§6.5、§6.6；`_analysis/m31_report.md` §10.2 相关；`_analysis/m36_report.md` 全文结论 | 加【E54 更正】块（保留原文） |
| 脚本注释 | `_analysis/m31d_pagetable_matrix.py`（0x712/0x702 标签 + 注释）；`_analysis/m31e_uc_mmu_probe.py`（文件头加"本探针 DACR=0xFFFFFFFF=全 manager，无判别力，不得引用"） | 直接改注释/加警告 |
| 已写 | `_analysis/m41_report.md`、`_analysis/m41_armv7_perms.py` | 已随计划提交 |

**A3. 审计脚本与复核**

- 新增 `_analysis/m41_doc_audit.py`：扫描 `*.md` / `*.py` 中 E54 错误短语（`AP=2（仅特权`、`AP=2 仅特权`、`仅特权页`、`只看 XN`、`只判 XN`、`两条都阻止`、`顺带放松 AP`、`边界第 15`、`第 15 条`、`DACR.*0xFFFFFFFF` 等），输出「命中 → 是否带更正标记/是否为更正本身」；目标：0 处未解释命中。
- `_analysis/verify_evening.py` 新增 **第 9 段 E54**：运行 `m41_armv7_perms.py`，断言输出含：`0x00000912` 解码为 `AP=2(URO_SRW`+`XN=1 dom=8`、`AP1 XN0 dom8 (0x502)` 的 `0x3C=False`、`AP2 XN0 dom8 (0x902)` 的 `0x3C=True`、`AP0 XN1 dom0 manager (0x012)` 的 `0x3C=True`、`DACR 0x5555FFFF` 说明；约 +21 s。
- 门禁：`check_all --fast` + 全量 pytest + verify + demo 关键模式 + selfcheck + consistency。

**A4. 交付**：`m41_report.md` 入账 E54；更正文档；`m41_doc_audit.py`；`verify_evening` 第 9 段；新增测试 ≥6；**1–2 个提交**（例：`E54 ARMv7 权限语义更正：AP=2 是用户只读、0x3C 仅 XN 挡、边界 15 作废`）。

### B. 真机语义审计 + 保真度清单（04:05–05:30）

**B1. 候选审计条目（≥12 条；至少覆盖）**

| # | 声明 | 现在的依据 | 审计动作 |
|---|---|---|---|
| 1 | AP / XN / domain / DACR 语义 | E54（`m41`） | 已完成；写入清单 |
| 2 | `SCTLR=0x00C5127F` 的位含义（M/A/C/I/V…） | m27a/m27b 的读法 | 逐位对照 ARMv7 SCTLR（Linux/QEMU 头文件）核对；写解码表 |
| 3 | 第二核写 DACR=0x5555FFFF、TTBR=0x40000000、页表 16 KiB 拷贝 | m25/m27b | 指令级复核（反汇编 + 计算）；已确认 DACR；补 TTBR/页表基址来源 |
| 4 | prefetch abort 的 LR = 故障地址 + 4（E48 打印 `PC-00000040`） | E48 实测 | ARM 语义：prefetch abort LR = 故障指令地址 + 4；核对 |
| 5 | 异常投递：CPSR→abort 0x17、SPSR=旧 CPSR、LR=pc+4、PC=0x0C、向量 0x0C→0x3764 | E48 代码 | 对照向量表内容与 ARM 异常模型 |
| 6 | SVC 向量路径：`svc_entry="lr_pc"` 给 LR=pc（已越过 SVC）、SPSR、SVC 模式；0x08→0x377C；`movs pc,lr` 返回 | E52 | 对照 ARM SVC 语义与固件向量入口；明确「直投 vs 向量」偏差 |
| 7 | cache 维护等待循环 0x381C/0x3834：跳过 + 置 Z=1 等价于"已完成" | E52 | 读出循环原文与被轮询寄存器，说明「分派语义等价、时序不等价」（边界 14） |
| 8 | User 模式进入：`0x020B5158 subs pc,lr,#4` 从 SPSR=0x10 恢复 CPSR → User/ARM（**E55 更正**：直接结果 0x00000010；第 59334 条起 C=1 才是 0x20000010；418,334 时一致） | E39/E53 | 核对 `subs pc,lr,#4`（S 位 → 拷 SPSR）；CPSR 位解码 |
| 9 | 0x3C/0x40 路径：thunk 0x0100F3A8 → `b 0x3C` → `push` → 0x40 处顺序的 `bl 0x0100F564` → …（**E55 更正**：不是 `b 0x40`） | E41/E48 | 核对跳转链；0x40 为何在故障+4（LR 语义） |
| 10 | 真机 MMU 开后向量区 XN=1 ⇒ 任何异常双重故障锁死 | E48 §10.5 / 边界 10 | 结合 E54：低 1MB 是 client dom8 + XN=1；成立 |
| 11 | 固件 pabt 处理器「打印 + b .」不会恢复 | E46/E47/E48 | 已实测；保留；核对 `b .` 与打印链 |
| 12 | Unicorn `intno` 是 ARM 异常向量号（1=undef,2=svc,3=pabt,4=dabt,6=irq,7=fiq） | `secondcore.py` 注释 | 对 Unicorn/ARM 语义与实测（m3_a1_calib 等）复核；写清单 |
| 13 | A9 侧 SVC 号段 4..0x1B（0..3 致命转储）；C-Core 号段 0..5 / 6..0x10 | m24/m23 | 已有；抽查结论出处即可 |
| 14 | 宿主辅助清单：E48 清 XN + UART ready；E52 清 XN + c7 完成；`--core2-diag` 跳过 SCTLR；SVC 直投 | 各报告 | 集中进保真度清单；逐条标「改了什么 / 等价于什么 / 真机是否允许」 |

> **【E55 更正 · 2026-12-15 23:5x 补课】** 本表 8/9 两条已按 `_analysis/m42_semantics_audit.md` 更正（另有：0x0C 处是 `ldr pc,[pc,#0x18]` → 字面量 0x2C = 0x3764，不是「0x0C 处的字是 0x3764」）；并补注「ARMv7-A 无 double-fault 异常，边界 10 实为 pabt 向量取指自循环」。
> 另：`m25_core1_report` §7.1 向量表整表错位（已加【E55 更正】块）；异常入口 CPSR 掩码的 A/F 位、`intno` 注释/EXC_TABLE 映射 记为遗留（低危，未改代码）。证据见 `_analysis/m42_*`。

**B2. 交付**：`_analysis/m42_semantics_audit.md`（逐条 verdict + 依据；新错误 → 立即修并记 E55+）；`docs/PENTAX-K3II-保真度清单-2026-12-15.md`（宿主辅助 / 模拟器偏离 / 未建模 / 负结论 / 更正，一张表，给每条编号与出处）。

### C. 稳定性实证（04:05 起后台，贯穿；报告 05:00–06:00）

**C1. soak 工具**：`_analysis/soak/soak_pytest.py`
- 参数：`--runs N`（默认 10）、`--out _analysis/soak/`；每次：`Get-Date` 时刻 → `python -X faulthandler -m pytest tests -q -o addopts="-p no:cacheprovider"`（去掉 `-p no:faulthandler` 与叠加 `-q`，让 Python faulthandler 生效并打印汇总行）；
- 记录：exit 码、耗时、stdout/stderr 尾、`git rev-parse --short HEAD`、工作树是否脏、测试计数；写 `soak_result.json` + 摘要表；每次结束立即落盘（防挂起丢数据）。
- 崩溃判定：exit != 0；**用例失败** vs **原生崩溃**分开记（看是否有 `passed` 汇总行 + faulthandler 栈）。

**C2. 执行**：E54 落地且门禁绿后启动（约 04:05）；**后台 job** 串行跑 10 次（预计 70–90 min，期间可做 R1/R3 的静态/轻量工作，避免再开重仿真任务抢 CPU）；每小时检查进度；最终把本轮 N 次并入总账（旧代码 2/24；E49 修复后 17 次 + 本轮 N 次 + 收尾 1 次）。

**C3. 退出路径审计**（与 soak 并行，静态为主）
- 列出所有 `EmulatorSession(`、`Uc(`、`Cpu(` 的长生命周期使用点；检查：`run_ui.py`（`_close_session` + `os._exit` 兜底）、`app.py`（窗口关闭 → `session.close()`：是否确认线程已死？若仍活，退出时会不会走 finalize？）、`_dump_canvas.py`、tests、`_analysis` 脚本；
- 对 `app.py` 窗口关闭路径补一个「线程未停则记录 + os._exit 兜底」或确认 atexit 守卫覆盖（E49 的 `_stop_live_sessions` 已在 atexit；确认 `app.py` 与 `run_ui.py` 都在其保护内）；
- 产出：审计表（位置 / 是否 close+join / 兜底 / 风险 / 动作）；能修的小修 + 测试；不能修的写进清单。

**C4. 交付**：`_analysis/soak/soak_pytest.py` + `soak_result.json` + `REPORT-2026-12-15.md`；退出路径审计表；边界 11 更新。

### D. 图集入库 + 干净克隆 + 性能复测（05:30–07:00）

- **D1**：`.gitignore` 增加 `!_analysis/atlas/glyphs.bin`（放在 `*.bin` 之后）；`git add` 并提交 `glyphs.bin`（41,824 B）；确认 `git ls-files _analysis/atlas` 含它；
- **D2**：干净检出验证：`git archive HEAD` 到临时目录（或 `git worktree`/`git clone` 本仓库到 temp）→ 复制 `_analysis/p0_image.bin`（它仍不入库；`run_ui` 需要）→ 运行 `run_ui.py --selfcheck`，断言「字形图集：ok=True reason=ok entries=721 primed=721」；再测一次删掉 glyphs.bin 的回退（`ok=False` 或 fallback 原因）仍成立；
- **D3**：`atlas_build.py` 重建 → 与入库文件逐字节相同（m39 已验证确定性，复跑一次）；重建 28 s 口径保留；
- **D4**：性能复测：`_analysis/atlas/atlas_bench.py --samples 3`（A/B 交替）；端到端含建机器（`--e2e-samples` 可调）→ 与 1602.5→7.3 ms / 3069→1402 ms 对照，写区间与样本数；
- **D5**：文档：README「图集不进库」改「图集入库（41,824 B，指纹 fail-closed；重建命令…）」；atlas 报告加 2026-12-15 追记；入口写清；测试若假设「图集不在库」需调整（新增测试：`glyphs.bin` 在 `git ls-files` 中 / 干净检出可用）。

### E. 测试 / 复核 / 收口（07:00–09:00）

- **E1 测试**：目标 **468 → ≥480**：E54 ≥+6；atlas/干净检出 +2–4；soak/退出路径 +2–4；审计驱动 +1–2。每项测试都要能指回实测/判据；不合并/不删测试；不足如实写。
- **E2 verify**：`verify_evening.py` 加第 9 段 E54（+~21 s）、必要时第 10 段 atlas-in-git/干净检出（轻量，不跑 28 s 重建）；总时长控制在 ~3 min 内。
- **E3 文档**：`当前入口-2026-12-15.md`（新接手第一读，E54/保真度清单/图集/稳定性口径）；`收口 v17.0`（或 v16.1，视改动规模；建议 v17.0：E54/E55… + 清单 + 数字 + 诚实边界）；`自主推进-2026-12-15.md`（每小时小节）；README 指针；缺失项总表更新块；`consistency_check` 必须过。
- **E4 收尾门禁（08:20 起）**：`check_all --fast`、全量 pytest、`verify_evening`、`run_demo` 关键模式（fast/screen/bringup/core2/fatal/svc-fw）、`run_ui --selfcheck`、`consistency_check`、`git status --porcelain` 空；数字重测写终值；最终提交（`Get-Date` 现算时刻）。
- **E5 汇报**：中文总结（数字/更正/边界/遗留/入口）。

---

## 6. 里程碑（最坏情况配速；可提前，不可默默延后）

| # | 时间窗 | 内容 | DoD |
|---|---|---|---|
| **M35** | 02:50–03:50 | E54 全量落地（A1–A4） | grep 审计 0 未解释；decode/输出/文档/测试；check_all + 全量 + verify 绿；提交 |
| **M36** | 03:50–05:20 | 真机语义审计 + 保真度清单（B；R1 并行） | m42 报告 ≥12 条；清单 v1；新错误修正/入账 |
| **M37** | 03:50–06:00（后台） | 稳定性 soak 10 次 + 退出路径审计（C；R2） | 10 次 exit 记录；REPORT；审计表；边界 11 更新 |
| **M38** | 03:00–05:00（并行） | 图集入库 + 干净克隆 + 性能复测（D；root 已入库 2f7f3ac，R3 验证完成） | glyphs.bin 入库；干净检出 entries=721 primed=721；回退仍绿；n≥3 复测；文档 |
| **M39** | 05:20–06:50 | 测试 ≥480、verify 扩展、入口/收口草案、README（E1–E3） | 测试达标或如实写；verify 全 OK；文档过 consistency |
| **M40** | 06:50–07:10 | 第 4 次整点（06:50）+ 收口终值定稿 | 收口 v17.0 数字填死 |
| **M41** | 07:10–07:30 | 收尾门禁 + 最终提交 + 汇报（E4–E5） | 七项门禁全绿；树干净；07:30 前完成 |

**优先级（冲突时按此砍）**：M35(E54) > M36(语义审计) > M37(稳定性) > M38(图集) > M39(测试/文档)。

---

## 7. 关键操作方法（照着做）

### 7.1 E54 的文档清扫顺序

1. 先改**代码 + 输出 + 测试 + verify**（可执行、可判定）；跑 `check_all --fast` + 全量 pytest；
2. 再改**当前向**文档（README / 缺失项总表 / 新入口）；
3. 给**历史向**文档加更正块（v16 收口 §1/§7.7/§10.2/§10.5/§14/§15.6 优先；v15/v13/推进记录/本轮计划 12-14 一次）；
4. 跑 `m41_doc_audit.py`，把剩余命中逐条处理（改 / 加更正标记 / 列入允许清单并写原因）；
5. 跑 `consistency_check.py`；提交。

### 7.2 soak 命令（后台，不改 pytest.ini）

```powershell
$PY = 'C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe'
& $PY -u _analysis/soak/soak_pytest.py --runs 10
```

- 每次命令：`& $PY -X faulthandler -m pytest tests -q -o addopts="-p no:cacheprovider"`（单项 `-q`，保留 `[100%]` 汇总行；`-X faulthandler` 在原生崩溃时给 Python 栈）；
- 结果落 `_analysis/soak/`；若崩溃：保留 stdout/stderr、Windows 事件/`%LOCALAPPDATA%\CrashDumps`（历史实测唯一落盘处）、记录时刻与前后用例；不要清掉现场。

### 7.3 干净检出验证（不影响当前工作树）

```powershell
# 临时目录；git archive 不含 _analysis/p0_image.bin（*.bin 忽略），需手动复制
git archive --format=zip -o "$env:TEMP\k3ii_head.zip" HEAD
# 解压到 $env:TEMP\k3ii_clean；复制 _analysis/p0_image.bin 与 _checkpoints（若测 bringup）
& $PY run_ui.py --selfcheck    # 期望「字形图集：ok=True reason=ok entries=721 primed=721」
```

### 7.4 探针/证据纪律

- 每条新结论：脚本 + 实测输出 + 报告 + 可复跑命令；**推断与实测分栏**；
- 「真机语义」必须给规范/参考实现出处（Linux hwdef / QEMU 源码行 / ARM ARM 条款）或标注【推断】；
- 任何"让某条路跑通"的宿主改动 → 进保真度清单（改了什么/为什么/真机是否允许）；
- 镜像零补丁：只在运行期内存改；`p0_image.bin` 不许改。

---

## 8. 并行分工（Agent Teams，最多 4 个子代理）

| 角色 | 任务 | 写入域 | 依赖 | 硬约束 |
|---|---|---|---|---|
| **R1 语义审计员** | B1 审计表（≥12 条）+ `m42_semantics_audit.md`；只读代码/文档；发现错误交 root | `_analysis/m42_*` | 04:05 起 | 不改 `k3ii/`/`tests/`/`docs/`；不改镜像 |
| **R2 稳定性** | C1 soak 工具 + N 次全量 + 报告；C3 退出路径审计表 | `_analysis/soak/**` | 04:05 起（E54 测试定稿后） | 不改 `k3ii/`/`tests/`；不并发再跑重仿真；崩溃现场保留 |
| **R3 图集/交付** | D1–D4：入库验证、干净检出、确定性、性能复测；文档建议 | `_analysis/atlas/**`；可改 `.gitignore` | 05:30 起 | 不改 `k3ii/`/`tests/`/`docs/`（README 由 root 改）；出问题先报告 |
| **root（lead）** | E54（代码/测试/文档/verify）、集成、文档/收口、门禁、提交、最终汇报 | 全部（与子代理协商写域） | — | 每小时 ≥1 提交；结论入账 |

**调度规则**：① 同一时刻最多 2 个重 CPU/仿真任务（soak 算 1 个；其它仿真探针算 1 个）；② 子代理只写各自写入域，**不改业务代码**；需要改 → 给 root 提 patch/建议；③ 子代理交付：结论（带【实测】）+ 复现命令 + 报告路径；④ root 负责最终 diff 审查与门禁；⑤ 子代理的"未验证/负结论"照样入账。

---

## 9. 门禁与纪律

| 检查 | 命令 | 通过线 |
|---|---|---|
| 快速门禁 | `& $PY -u _analysis/check_all.py --fast` | 四项全绿（~30–40 s） |
| 测试 | `& $PY -m pytest tests -q` | 起步 **468**；收尾 **≥480**（不足如实写）；exit 0 |
| 一条命令复核 | `& $PY -u _analysis/verify_evening.py` | 9–10 段全 [OK]、exit 0 |
| 演示 | `run_demo.py --core2 / --core2-fatal / --core2-svc-fw`（及 fast/screen/bringup） | exit 0；输出为 E54 更正版 |
| UI 自检 | `& $PY -u run_ui.py --selfcheck` | exit 0；含「字形缓存 / 字形图集」行 |
| 文档一致 | `& $PY -u _analysis/consistency_check.py` | exit 0（每次改文档后必跑） |
| 冻结基线 | `tests/test_run_profiles.py` | 3,539,094 / 1,247 / 37 / 0 / `Root` 不许变 |
| 工作树 | `git status --porcelain` | 收尾时为空 |

**每小时复合确认（固定 6 步）**：① `Get-Date` 取时刻；② `git status` + `git log -1`；③ 跑门禁（动过 k3ii/tests → check_all --fast + 全量；没动也跑 check_all --fast）；④ 写每小时小结进 `docs/PENTAX-K3II-自主推进-2026-12-15.md`（做了什么/数字/证据/下一步）；⑤ 提交（消息含 `Get-Date` 现算时刻 + 一句话结论）；⑥ 对照 §6 里程碑复确认方向。

**文档纪律**：改文档「先读 → 断言非空 → 另写」；历史向不改原文，只加更正块；**提交消息时刻用 `Get-Date` 现算拼入**。

---

## 10. 风险与止损

| 风险 | 触发条件 | 动作 |
|---|---|---|
| E54 扫尾拖成无底洞 | 超过 90 分钟仍未清完 | 先保「代码/输出/测试/verify + 当前向文档」，历史向按文件批量加统一更正块；剩余列入遗留 |
| 审计又发现硬错 | 任何一条 verdict=错 | **立刻停下来修正**（E55+），同步文档；把该条写进 m42 与收口 |
| soak 出现崩溃 | 某次 exit≠0 / faulthandler 有栈 | 保留现场；判定用例失败 vs 原生崩溃；能修则修，不能修给复现命令 + dump；不掩盖 |
| 全量 pytest 变红 | 任何失败 | 停新任务，先修/回退（`git checkout --` 相关文件），不许先提交再说 |
| 图集入库引发问题 | 测试/指纹/干净检出失败 | 回退入库提交，保持现状，写清原因；把「不进库」保留 |
| 会话挂起（历史 3 次） | 无消息/工具中断 | 每步小提交、结果即时落盘；恢复后重新 `Get-Date` 并重测收尾数字；不把旧数字当刚测的 |
| 子代理冲突/越界 | 写域重叠或改了业务代码 | root 仲裁；以 root 重跑为准；保留双方数据与差异解释 |
| 时间不够 | 08:15 仍未完成 M39 | 砍低优（额外审计条目/额外测试/性能复测），保 E54 + 门禁 + 收口 + 汇报 |

---

## 11. 明确不做（本轮）

1. **不重开**已结案方向：P0/第二核卡点、排版、图标、触发/推帧、按键采样、事件消费、116 服务槽、设备中断建模（除非出现新证据）；
2. **不改镜像**、不改冻结基线、不改既有历史报告正文（只加更正块）；不删旧证据脚本；
3. **不建模**真机 cache 维护时序/自研 MMU 判定（模拟器已按 ARM 语义判 AP/XN/domain；无真机参照的时序不编造）；
4. 不做新页面/机身/观感/音频/镜头；不为凑测试数写无意义测试；不把推断写成实测；
5. 不把 E54 旧错误说法再传播（grep 审计必须为 0 未解释命中）。

---

## 12. 交付物

| # | 交付 | 文件 |
|---|---|---|
| 1 | 本轮计划（本文件） | `docs/PENTAX-K3II-自主长程计划-v17.0-2026-12-15.md` |
| 2 | E54 证据 + 探针 | `_analysis/m41_report.md`、`_analysis/m41_armv7_perms.py`、`_analysis/m41_doc_audit.py` |
| 3 | E54 落地（代码/输出/测试/文档） | `k3ii/host/core2boot.py`、`run_demo.py`、`tests/test_host_core2boot.py`、README/入口/缺失总表/历史更正块 |
| 4 | 语义审计 + 保真度清单 | `_analysis/m42_semantics_audit.md`、`docs/PENTAX-K3II-保真度清单-2026-12-15.md` |
| 5 | 稳定性 soak + 退出路径审计 | `_analysis/soak/soak_pytest.py`、`soak_result.json`、`REPORT-2026-12-15.md` |
| 6 | 图集入库 + 干净检出 + 复测 | `.gitignore`、`_analysis/atlas/glyphs.bin`（入 git）、atlas 报告追记 |
| 7 | 过程记录（每小时） | `docs/PENTAX-K3II-自主推进-2026-12-15.md` |
| 8 | 收口 + 入口 | `docs/PENTAX-K3II-收口-v17.0-2026-12-15.md`、`docs/PENTAX-K3II-当前入口-2026-12-15.md`、README 指针 |
| 9 | 复核 | `_analysis/verify_evening.py`（+E54 步）、`check_all --fast`、全量 pytest、demo/selfcheck/consistency |
| 10 | 测试 | 468 → ≥480 |

---

## 13. 立即开工（第一小时动作）

```powershell
$PY = 'C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe'
& $PY -c "import datetime; print(datetime.datetime.now().isoformat())"   # 取本机时间（不靠估算）
git status --porcelain; git log --oneline -1
& $PY -u _analysis/m41_armv7_perms.py                                     # E54 复核（21 s）
& $PY -u _analysis/check_all.py --fast                                   # 起跑门禁（~35 s）
```

**顺序**：① 提交本计划 + m41 证据（1 个提交）→ ② A1 代码/输出/测试 → ③ A3 verify + grep 审计 → ④ 全量 pytest + check_all → ⑤ A2 文档清扫 → ⑥ 提交 E54 → ⑦ 启动 soak（后台）→ ⑧ 04:00 第 1 次整点检查（写推进记录 §1 + 提交）。

---

## 14. 变更记录

| 日期时刻 | 版本 | 变化 |
|---|---|---|
| 2026-12-15 02:45 | v17.0（起跑版） | 新建。现状复核（02:32–02:35）；E54 新发现（AP=2 误读 / 边界 15 作废 / DACR 0x5555FFFF）；方向判断（语义审计 + 稳定性实证 + 图集入库 + 收口）；G1–G5；A–E 主线；M35–M41；分工；风险与不做清单 |
| 2026-12-15 02:47 | v17.0（执行基线） | 用户 goal 确认：**7:30 前自主推进**；执行窗口 **02:50 → 07:30**；每小时检查 **03:50 / 04:50 / 05:50 / 06:50**；收尾 07:00–07:30；M35–M41 时间重排（目标不变） |
| 2026-12-15 ~03:05 | v17.0（异常终止） | **会话异常终止**（最后落盘 03:04:45）；此时 E54 代码/测试/verify/文档清扫与 R4 已完成但**未提交**；R3 实测完成（报告未落盘）、R2 仅工具、R1 无产物；03:50–06:50 整点与 07:00–07:30 收尾**未执行**；**07:30 目标未达成**（中断 13h17m） |
| 2026-12-15 16:23–17:0x | v17.0（恢复与收尾） | 16:23 收到「任务异常终止，检查实际进度」；重跑门禁（doc audit 0 未解释 / check_all 四绿 31.7 s / 全量 **476 项 exit 0 6m12.8s** / verify **9 段 16 项**全 OK）；提交 E54 `fceb68f`、G2/G3 `297d8a8`；写收口 v17.0 / 当前入口-2026-12-15 / 保真度清单 / 推进记录；clean-tree soak run 02。达成：G1 ✅ / G3 ✅ / G2 ◕（2 次，原定 10）/ G4 ❌（独立审计未做，清单汇编）/ G5 ◕（476，目标 480） |
| 2026-12-15 23:17–2026-12-16 00:59 | v17.0（goal round 1 补课） | 23:16 goal round 1/256 重新 armed → 补 16:45 遗留：G4 `_analysis/m42_semantics_audit.md`（14 verdict：12 成立 / 2 E55 措辞错）+ 4 part + F1–F35 复核 ✅28/⚠️6/❌1；soak v17.1 10/10 exit 0（mean 6m48.1s）；测试 **481**；E55 6 条（4 文档已改 / 2 代码级低危遗留）；提交 `7ca6132`→`261dcb6`→`e50bc53`→`1ed05ba`→`00e2023`→终值 |
