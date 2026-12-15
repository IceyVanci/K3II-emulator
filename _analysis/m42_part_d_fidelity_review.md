# m42 part D — F1–F35 保真度清单逐条独立复核

> 审计人：g4-fidelity（Part D） ｜ 时刻：2026-12-15 23:48（Get-Date 现算，Asia/Shanghai） ｜ 只读复核；未改任何代码/文档
> 复核对象：`docs/PENTAX-K3II-保真度清单-2026-12-15.md`（72 行，F1–F35）
> 基线：HEAD=`261dcb6`（复核开始 23:29 时为 `7ca6132`；23:38:40 root 提交 `261dcb6` 修 soak 账本用例）；工作树只有 `_analysis/soak/soak_result.json` 与 root 的 soak 备份（非本次改动）
> 唯一写入：本文件 `_analysis/m42_part_d_fidelity_review.md`。未跑全量 pytest、未跑重模拟器任务；只做读文件、位级复算、capstone 静态清点、两次 <5 s 的低指令数探针、一次 4 s 的文本 grep。

## 结论摘要（一句话 + 是否有错需要 E55）

**F1–F35 的结论面全部立得住**：宿主辅助／模拟器偏离／已更正／负结论／边界与现行报告、代码、镜像位级复算一致，**没有发现新的语义硬错**；发现 **1 条数字错误**（F17 的 4 个封装指令数 33/46/33/35 → 实为 36/47/34/36，合计 153）和 **5 条引用出处问题**（F6、F16、F26、F27、F30），F33 的 19/19 是 16:45 的时点快照（之后续跑出现新加用例 testbug，root 已归档并重启）。**E55 候选 1 条：F17 数字（低危；「4 个全是薄封装」的结论不变）**。

统计（依据对得上）：**✅ 28 ／ ⚠️ 6 ／ ❌ 1**。⚠️=F6、F16、F26、F27、F30、F33；❌=F17。

## 复核范围与方法（可复核）

- 读清单全文（L1–L72）、m41_report（E54，12509 B）、m31/m33/m34 报告、m22_layout_report、m25_draw_report、m23_icon_report、m24_core1boot_report、m25_loader_report、m25_core1_report、atlas REPORT-2026-12-14/15、soak REPORT-2026-12-15、crashhunt REPORT-2026-12-14、v13/v15/v16/v17 收口与计划、入口-2026-12-15。
- 位级复算（自写 stdin Python，只读镜像）：描述符 0x912/0x902/0x502/0x012/0x712/0x702/0xD12/0xD02/0x00100C12/0x01000C1E/0x02000C1A/0x4000C12；DACR 0x5555FFFF 与 0xFFFFFFFF；SCTLR 0x00C5127F；镜像 `Fatal` 字符串计数；fatal 格式串位置；BL 到 0x02135628 的静态调用点计数。
- 静态清点（capstone）：4 个封装 W0–W3 的指令数与区间；0x026FEB30 的 store 数；0x026FEBAC 跳板；调色板字面量出现次数。
- 低指令数探针（允许的轻量）：`m33e_lowitcm_full.py` 200,000 条 → 读低 ITCM 向量表与 0x3740–0x3960 反汇编（4.3 s）；另写 stdin 探针跑到 16,480 条并停（验证 SCTLR 写位置）。**没有重跑 418,334 / 470,000 / 2,000,000 条级实验**。
- 文本审计：`python -u _analysis/m41_doc_audit.py` → `命中 151 处（已解释 151 / 未解释 0）`（4 s；入口写的 130 是当时数，之后新增文档；不是错）。
- 外网：`web_fetch` 试 Linux hwdef(raw.githubusercontent) 与 git.kernel.org 均 10 s 连接超时 → 规范原文本轮未重取；ARM 语义采信 `m41_report.md` §1 的 Linux hwdef/QEMU 引用，并用位级复算+本地 Unicorn 行为交叉验证。
- 未在真机验证（沿用 m41 §6）：真机 DACR/页表读法与「真机会怎样」均为规范推断。

## 逐条 verdict（主表）

| # | 原行要点（旧文出处） | 现在依据（文件:行） | 独立复核动作与结果 | 依据对得上 | verdict | 建议复核标记 |
|---|---|---|---|---|---|---|
| **F1** | `--core2-fatal`：清 XN 0x912→0x902（只改 XN、AP 仍 2）；USIO 0x3008005D=0x04；ARM 语义投递 pabt（清单 L15） | `k3ii/host/core2boot.py:216-297`；`_analysis/m31_report.md:43-58`；`m41_report.md:120,129` | 读码：`e1=e0&~0x10`→0x902；CPSR→abort 0x17+SPSR=cpsr+LR=pc+4+PC=0x0C；200k 探针读到向量 0x0C→0x3764；`m31i_result.json` fault pc=60/cpsr=0x20000010/patched=0x902/uart_text 42 字 | ✅ | 已实测+与规范一致 | ✅ 23:48 复核（E54 后） |
| **F2** | `--core2-svc-fw`：清 XN（同 F1）+ 0x381C/0x3834 等待循环跳过并置 Z=1；真机向量区 XN=1 仍会锁死（清单 L16） | `core2boot.py:192-201,236-256,298-306,364-376`；`m34_report.md:12-30`；`m34_result.json` | `WAIT_LOOPS=(0x381C,0x3834)`；反汇编 0x381C=`mrc …,c7,c10,3; bne`、0x3834=`mrc …,c7,c14,3; bne`；代码 `CPSR=Z` 且 `PC=addr+4`；m34 结果：vector 1104 SVC，handler=1104、dispatch=1103、wait 1 次@14364、里程碑 9/9 | ✅ | 已实测+与规范一致 | ✅ 23:48 复核 |
| **F3** | `--core2-diag`：跳过第 16,480 条 SCTLR 写（MMU 不开），物理寻址；非真机语义（清单 L17） | `run_demo.py:154-161,187-189`；`core2boot.py:215-218`；`_analysis/m27a_sctlr.py:2,69-70` | 自写探针：`SCTLR_WRITE first hit at n=16480`（pc=0x020B4D44，spin=2）；0x020B4D44=0xEE011F10，0x020B4D48=0xE12FFF1E（bx lr）；`mmu=off` 把 PC 置 0x020B4D48 只跳过写 | ✅ | 已实测 | ✅ 23:48 复核 |
| **F4** | 默认 SVC 直投（`svc_entry="lr_pc"`）跳过固件 0x08→0x377C；真机 MMU 开后低 1MB（client dom8）XN=1→异常取向量会锁死（清单 L18） | `core2boot.py:181`；`k3ii/engine/secondcore.py:229-230,260-291,272-274`；`m33_report.md:7-8,45-50`；`m41_report.md:128` | 读码确认 `svc_entry='lr_pc'` → `target=SVC_DISPATCH=0x020B4EC4`、SVC 模式、SPSR=old、LR=pc（越过 SVC 的 PC，让 [lr-4] 取到 SVC 字）；m34 vector 对照 1104 次经 0x377C；`0x912` dom8 XN=1 | ✅ | 已实测+与规范一致 | ✅ 23:48 复核 |
| **F5** | cache 维护时序：模拟器「立即完成」→ 分派语义等价、时序不等价；无真机参照不建模（清单 L19） | `core2boot.py:248-251`；`m34_report.md:32-38`；v16 §13.3/§15.6-14 | 代码把等待循环直接跳完并置 Z（m34 实测 wait=1 次@0x381C）；「真机会耗时、时序不等价」按 ARM 维护完成位语义【推断】，无真机计时参照（m41 §6 同口径） | ✅ | 推断 | ✅ 23:48 复核（推断已标注） |
| **F6** | 图集复用：24×48 位图按 (字符,前景,背景) 落盘；下一进程灌回 GlyphCache（指纹 fail-closed）；宿主缓存，不造字，不改标注/像素（清单 L20） | `k3ii/ui/glyph_atlas.py:2,26-35,81,221-240`；`_analysis/atlas/REPORT-2026-12-15.md:12-29,103-110`；`REPORT-2026-12-14.md` | 解析 glyphs.bin 头：magic `K3IIGLY0`、entries=721、cell 24×48（4608 B）、7 组配色（103 字×7）、含 image_sha16/renderer_digest；读码 key=(码位,前景,背景)、reason 枚举含 fingerprint 等 fail-closed 路径 | ⚠️ | 已实测 | ⚠️ 23:48 复核（改引用：E51，非 E53） |
| **F7** | 第二核交班字投递：A9 写 0xC0001FFC=0xA55A5AA5；自旋第 2 圈后投递；值取自宿主内存；硬件时序未建模（清单 L21） | `core2boot.py:112-142,177-181,206-210`；`_analysis/m24_core1boot_report.md:117,130-136` | 读码：`host_handoff` 先读内存/写钩子捕值，返回 `value`；`deliver_iter=2`，`SPIN_LD` 计到 2 时把 `value` 写 HANDOFF；m24：A9 第 666,742 条写 mag、第二核 ins=3 写 0xFFFFFFFF 后自旋；不投递控制组自旋 74,997 圈 | ✅ | 已实测 | ✅ 23:48 复核 |
| **F8** | 交互/触发/排版/图标/肩屏/机身 = 宿主（或界面示意），不冒充固件（清单 L22） | v16 §4 边界 1–8；入口 §5；v15 §1；本表 F17–F21/F28–F30 | 逐项对照本表 F17–F21（排版/触发/推帧/图标/事件）与 F28–F30（背屏/肩屏/键语义）；无一项把宿主写成固件；负结论见 v13 E1/E24/E25、m22/m25/m23 报告 | ✅ | 已实测 | ✅ 23:48 复核 |
| **F9** | E46/E47：镜像有 Fatal Error；文案与向量错位；打印故障地址 0x3C → 更正：无 Fatal（0 命中）；无错位；真串 `C Core Prefech Abort before PC-%08X!`；打印 LR=故障+4=0x40（清单 L28） | `m41_report.md:12-18`；v16 §10.4（L221-230）；`m31_report.md:52,60-69`；`m31i_result.json` | 自扫镜像 `Fatal` 命中 0；三条串 @0x020B52F0/0x020B5320/0x020B5348（Prefech 拼写为固件原文）；200k 探针：0x0C→0x3764→bl 0x0100F7F8→0x020B5278→串 0x020B5320；m31i fault pc=60 → 输出 PC-00000040；LR=pc+4 | ✅ | 已实测 | ✅ 23:48 复核 |
| **F10** | 旧：低 1MB「AP=2（仅特权）」⇒ User 取指被 AP 挡 → 0x912=dom8(client)+AP=2（URO_SRW 用户只读/特权读写）+XN=1；「仅特权」是 AP=1；0x3C 只由 XN=1 挡（清单 L29） | `m41_report.md:12-22,36-43,99-108,116`；`core2boot.py:50-57,68-69` | 自算：0x912 → AP=(>>10)&3=2、dom=(>>5)&0xF=8、XN=(>>4)&1=1、type=2、PA=0；0x902 仍 AP=2 仅 XN=0；`0x502` AP=1；核对 m41 §3 五变体与 §2 48 格 | ✅ | 已实测+与规范一致 | ✅ 23:48 复核（E54 二次） |
| **F11** | 旧：「模拟器只看 XN」「真机 XN=0 时 AP=2 仍拒 User」「两条都阻止」→ Unicorn 同时判 AP/XN/domain（0x502 拒；0x012 dom0 manager 放行）；真机 XN=0 时 AP=2 允许 User 取指（清单 L30） | `m41_report.md:47-86,118-120`；`m41_armv7_perms.py:96-104,147-151`；`core2boot.py:53-54` | 位级：0x502→AP=1/dom8/XN=0（User 应拒）；0x012→AP=0/dom0/XN=1（manager 跳过）；0x902 AP=2/XN=0 User 放行；m41 Part B：0x502/0x912/0xD12 pabt@0x3C ins=418,334，0x902/0x012 跑满 470,000；48 格=2 DACR×2 模式×2 dom×3 AP×2 XN | ✅ | 已实测+与规范一致 | ✅ 23:48 复核 |
| **F12** | 旧边界 15：「清 XN 顺带放松 AP」→ 作废：只改 XN、AP 仍 2；模拟器与真机一致；清 XN 仍是显式宿主辅助（清单 L31） | `m41_report.md:120,126-130`；v16 §14.3（L420-429）、§15.6-15（L505）、§16（L540）；`core2boot.py:272,285` | 读码 `e1=e0&~0x10`；`0x912&~0x10=0x902`：AP 位不变（仍 2），不是改 AP=1/3；v16 边界 15 已划掉并注 E54；`m41_doc_audit.py` 151 命中/0 未解释 | ✅ | 已实测+与规范一致 | ✅ 23:48 复核 |
| **F13** | 旧：固件 DACR=0xFFFFFFFF（全 client）→ 实际 0x5555FFFF：dom0–7 manager／dom8–15 client；0xFFFFFFFF 是全 manager（清单 L32） | `m41_report.md:19-20,92-95,117`；`core2boot.py:67,73-75` | 自算：0x5555FFFF 低 16 位 0xFFFF→dom0–7 全 3(manager)，高 16 位 0x5555→dom8–15 全 1(client)；0xFFFFFFFF 的 16 组全是 3；m41 的 OR 序列（3 OR 0xC OR … OR 0x40000000）自算=0x5555FFFF | ✅ | 已实测+与规范一致 | ✅ 23:48 复核 |
| **F14** | 旧：m31d 的 0x712/0x702=AP=2 dom0 → 实为 AP=1 dom8（标错）；m31e 用 DACR=0xFFFFFFFF（全 manager）无效、不得引用（清单 L33） | `m41_report.md:61-68,121-122`；`m31d_pagetable_matrix.py:14-21,43-48`；`m31e_uc_mmu_probe.py:6-9,35-36`；`m31d_result.json` | 自算：0x712/0x702 → AP=(>>10)&3=1、dom=(>>5)&0xF=8；m31d_result 6 行（handler_hit 0/1 与 XN 对齐）；m31e 代码用 `mvn r0,#0` + `mcr c3,c0,0` 写 DACR=0xFFFFFFFF（全 manager）；m31d 已加 E54 注释 | ✅ | 已实测+与规范一致 | ✅ 23:48 复核 |
| **F15** | 旧「ITCM 开头 10 KB 缺装载来源」→ 作废：零初始化栈区（E36），0x00100000–0x001027FF 无装载者也不该有（清单 L34） | `m25_loader_report.md:1,20-22,268-300`；v16 §1 E36（L28）、§4-8（L84） | 读报告：0/10 装载表项目的落该区、282 静态站点 0 写基址、A9 3,539,094 条 0 写 0 读 0 取指、第二核 1,036 次写全是栈帧；`0x2800` = 10240 B = 10 KiB；与 v16 E36 一致 | ✅ | 已实测 | ✅ 23:48 复核 |
| **F16** | pytest 偶发 0xC0000005 = 用例/引擎 bug → 根因 uc_close × 仍在 emu_start 的 k3ii-session 线程；已修（E49）；套件侧触发链仍无证据（清单 L35） | `crashhunt/REPORT-2026-12-14.md:19-37,289-295`；v16 §11（L246-284）；`k3ii/ui/session.py:140-171,243-255`；`run_ui.py:186-200` | 读 crashhunt：复现 4/4 崩、A/B 8/8 clean vs 4/4 crash、minidump 栈 uc_close/emu_start；读 session.py 现有 `_stop` 分片 100,000/片 + `thread_alive_after_close`；`run_ui.py` `os._exit(0)` 兜底。注意：crashhunt 报告写于修复前、只给「修复建议」；「已修」须补引 v16 §11 | ⚠️ | 已实测 | ⚠️ 23:48 复核（补引 v16 §11） |
| **F17** | 排版=宿主：4 个 draw_string 调用点全是薄封装（33/46/33/35 条指令，合计 147）（清单 L41） | `m22_layout_report.md:73,95,112,122,135`；**对照** `m25_draw_report.md:51-57`；镜像 capstone | 按 m25 边界重算：W0 0x25C9744–0x25C97D4=**36**；W1 0x269F430–0x269F4EC=**47**；W2 0x283EDF4–0x283EE7C=**34**；W3 0x2862880–0x286290C=**36**；合计 **153**（capstone 逐条一致）；m22 的 33/46/33/35=147 在 epilogue 前截断，已过时 | ❌ | 有错（E55 候选） | ❌ 23:48 复核（数字改 36/47/34/36） |
| **F18** | 触发=宿主：100 函数 / 258 调用点命中 0（正控 SVC 3,641）（清单 L42） | `m25_draw_report.md:17,57,323-355`；`m25_draw_report.md:68,344` | 算术核对 27+224+2+5=258；报告 P1(3.5M) 100 函数+258 点全 0，正控 0x022EC204=3,641；P2 1,001,820 条全 0、正控 421；未重跑动态窗口（读报告，脚本可复跑） | ✅ | 已实测 | ✅ 23:48 复核 |
| **F19** | 推帧=宿主：0x026FEB30 getter 0 store；0x026FEBAC→D-cache 清+无效化 0 store；DPU 窗口写 0（清单 L43） | `m25_draw_report.md:18,231-319` | capstone 复核 0x026FEB30 全段（到 0x026FEBE0）56 条指令 **store=0**；0x026FEBAC 只有 1 条 `b 0x272C628`；读报告 §4.3：DPU 写 0（动态 P1 3.5M / P2 1,001,820 条）、commit 0x2080001C 从未写 | ✅ | 已实测 | ✅ 23:48 复核 |
| **F20** | 图标=宿主（固件无位图表）：三元组搜索 0 候选；调色板 1 处加载（清单 L44） | `m23_icon_report.md:5,13,163-181,187-190` | 自算：镜像里字面量 0x029E399C 出现 **1** 次；0x0282AAC8 的 ldr r5,[pc,#0x24C] → 0x0282AD1C 存 0x029E399C；与「全镜像仅此一处加载」一致；三元组候选 0 采信报告 | ✅ | 已实测 | ✅ 23:48 复核 |
| **F21** | 事件消费=无消费者：13 字节 memcpy 到 0x40080020；5,000,000 条内读 0 次（清单 L45） | v15 E24/E25（L75-76,105）；`m23_r07_readers.py`/`m23_r07_sites.py`；v13 E2 | 读 v15/v13：memcpy(0x40080020,status,13)（0x02035250）；5M 条 0 读、静态 5 处引用均为数据巧合；本轮未重跑 5M 条探针（读报告） | ✅ | 已实测 | ✅ 23:48 复核 |
| **F22** | 按键采样=C-Core 段不可达：自然启动跑不到 0x010026D8；折叠=固件、24/24 矩阵位可寻址（清单 L46） | v15 §1（L24）、§2（L50）；入口-2026-12-13 §4；`tests/test_keypad_matrix.py:81-118` | 读 `test_keypad_matrix.py`：`MATRIX_GROUPS,MATRIX_BITS=(3,24)`，`test_all_24_matrix_bits_are_addressable` 遍历 3×8；入口/v13：采样 0x010026D8 在 0x01000000 段 C-Core，本模拟器不可达 | ✅ | 已实测 | ✅ 23:48 复核 |
| **F23** | 116 服务槽登记者不在镜像：注册 API 静态 8 处/执行 4 处；120 槽 4 真登记（清单 L47） | v15 §2 L43、§4 L101；`m22_l2_static_xref.py:1-16`；`m22_l2_who_runs.py:1-20`；v13 E2 L107 | 自扫镜像 BL 到 0x02135628：**8** 处（0x213b8f8…0x2143aec，与 m22_l2_who_runs CALLS 一致）；读报告：启动只执行 4 处（17/9/8/40）、120 槽×56B、4 槽真登记、其余 116 桩 0x02135284 | ✅ | 已实测 | ✅ 23:48 复核 |
| **F24** | 第二核 pabt 处理器=打印 + `b .`，不恢复；输出 `C Core Prefech Abort before PC-00000040!`，停在 0x376C（清单 L48） | `m31_report.md:43-58,64-66`；`m31i_result.json`；`m31i_out.txt` | `m31i_result.json`：uart_text 长度 42（`C Core Prefech Abort before PC-00000040!..`）、final_pc=14188=0x376C；200k 探针反汇编 0x376C=`b 0x376C`；m31i_out：post-fault 指令 2,227；418,334+2,227=420,561 | ✅ | 已实测 | ✅ 23:48 复核 |
| **F25** | 第二核 0x3C 卡点=XN=1（client dom8）；真机同样 fault；0x912；0x902 可执行；AP=2 不挡（清单 L49） | `m41_report.md:72-86,99-108,127`；`m41_armv7_perms.py`；`m31d_result.json` | 同 F10/F11：位级 0x912 AP=2/dom8/XN=1；m41 Part B 0x902 执行 0x3C（ins=418,334）→470,000；0x912/0xD12 → pabt@0x3C；0x502 AP=1 XN=0 User 拒 | ✅ | 已实测+与规范一致 | ✅ 23:48 复核 |
| **F26** | 自然调度/自然屏幕帧/按键事件驱动=关闭：60,000,000 条内 14 界面站点 0 命中；显示任务 0 投递（清单 L50） | v13 E1（L106）；v13 M13（L75）；`_analysis/m14_b0_watch.py`；`缺失项总表`:87(E2) | 读 v13 E1：14=draw_string+glyph_blit+4 调用点+present×2+commit+api_upload+drv_upload+pump+键轮询+折叠（自数=14）；E2：显示句柄 105/106/107 整场零投递；M13 四证据在 v13 | ⚠️ | 已实测 | ⚠️ 23:48 复核（补引缺失项 E2） |
| **F27** | 设备中断建模=不做（成本极高、方向已关）；模拟器只投 timer IRQ 29（清单 L51） | `缺失项总表`:90(E5),133(§4)；v17 §2.2 L63、§11 L319→多；`k3ii/engine/cpu.py:72,340-392` | 读码：`timer_irq=29`，`raise_irq` 只在 `run` 的 timer/WFI 唤醒路径调用（cpu.py:381,392），devices 无 `raise_irq` 调用；v17 §2.2/§11 写「已结案/不重开」；**v16 §9 是五条命令，与中断无关**（引用错） | ⚠️ | 已实测 | ⚠️ 23:48 复核（改引用 v17 §2.2/§11） |
| **F28** | 背屏=「固件字库渲染·文案固件原文/排版与触发宿主（非自然调度）」；肩屏=宿主；机身几何=界面示意（清单 L57） | 入口 §5 L81；v16 §4 边界 1–8（L77-85）；v15 §1 | 逐句对照入口 §5 第 1 条与 v16 §4 第 1/5/6 条：一致（「文案固件原文」另见入口 §1.2）；无「自然调度」冒充 | ✅ | 已实测 | ✅ 23:48 复核 |
| **F29** | 文案编码由宿主解（固件无「解码→draw_string」封装）（清单 L58） | 入口 §5 第 2 条 L82；v16 §4-2 L78；m22_layout_report.md:18,144-147 | 读 m22：四路判据为负、258 个调用点窗口 `cmp #0x40`=0、`#0x1e` 仅 4 处同函数实参；`draw_string` 不认编码字节（实测 5JCTRPGUU）；与入口一致 | ✅ | 已实测 | ✅ 23:48 复核 |
| **F30** | 键语义（上下键、S1/S2）是推测/界面行为；矩阵采样在 C-Core 不可达（清单 L59） | 入口 §5 第 2 条 L82（不是第 6 条）；入口 §2 L23；v16 §4-6 L82；v13 §1 L24 | 文本核对：入口 §5 第 6 条是「07:30 目标未达成」；键语义/采样在 §5 第 2 条与 §2 三目标表（L23）、v16 §4 第 6 条；**条号错**；内容本身与 v13/v15 一致 | ⚠️ | 已实测 | ⚠️ 23:48 复核（改条号） |
| **F31** | 真机 cache 维护耗时未建模（F5）；真机 DACR/页表值来自镜像指令与模拟器行为，未在真机验证（清单 L60） | `m41_report.md:135-138`（§6）；v16 §13.3/§15.6-14；v17 §2.2 | 读 m41 §6：自述未在真机验证；F5 的耗时推断相同；本轮外网取 ARM 原文超时，采信 m41 §1 的 hwdef/QEMU 引用 + 本地位级复算 | ✅ | 推断 | ✅ 23:48 复核（标【推断】） |
| **F32** | 图集入库（G3）只把 41,824 B 宿主持久化缓存放进 git；p0_image.bin/_checkpoints 仍不入库；图集是宿主缓存（F6）（清单 L61） | `_analysis/atlas/REPORT-2026-12-15.md:20-29,103-110`；`.gitignore:4,7,10`；git ls-files / check-ignore | 实测：glyphs.bin=41,824 B、sha256=1435808346…5429、git ls-files 含它；`git check-ignore -v`：p0_image.bin→`.gitignore:4:*.bin`、boot.k3s→`.gitignore:10:_checkpoints/`；头部 entries=721 | ✅ | 已实测 | ✅ 23:48 复核 |
| **F33** | 套件侧 2/24 崩触发链仍无证据；E49 机制已修 + 修复后全量 19/19 exit 0（12-14 17 次 + 12-15 run01/02）；10 次 soak 未跑完（2/10）；单次 exit 0 不当必然（清单 L62） | `_analysis/soak/REPORT-2026-12-15.md:56-67`；v16 §15.4 L479；crashhunt §5.3；v16 §15.6-11；`_analysis/soak/ARCHIVE-2026-12-15-2328-testbug.md` | 读 soak §4：17+2=19 成立（17=16+1）；run01/02 tests_total=476（475 passed/1 skipped）、exit 0。**时点**：16:45 之后 23:28 `--resume` run03（新账本）因 23:28 新加 `test_soak_ledger_is_self_consistent` 在 `state=running` 时断言 `finished` → 1 failed（test_failure，非崩溃），root 归档并 23:38:47 重启 v17.1 10 次；23:45 快照 hours=1 ok（365.26 s），run02 进行中 | ⚠️ | 已实测 | ⚠️ 23:48 复核（加时点；见 §需修正 F33） |
| **F34** | 第二核「异常帧」是宿主按 ARM 语义投递（E48）；SVC 默认直投（F4）；`--core2-diag` 非真机语义（F3）（清单 L63） | v16 §10.5（L232-242）、§15.6 边界 9/10（L499-500）；`core2boot.py:257-289`；`run_demo.py:154-161` | 读 code：on_intr 仅 intno==3 且 fatal_exec 才投递（CPSR/SPSR/LR/PC 如上）；默认 svc_entry='lr_pc'；mmu='off' 跳过 SCTLR 写；三句与 v16/本表 F3/F4 完全一致 | ✅ | 已实测+与规范一致 | ✅ 23:48 复核 |
| **F35** | 模拟器只到「固件能跑 + 宿主触发固件绘制」的保真度：不是完整 SoC；DPU/USIO/调色板等按固件行为反推建模（清单 L64） | v13/v15 总论；缺失项总表 §0.5/§2；v17 §2.2；本表 F1–F34 | 综合口径：全表 28 条 supporting 均指向宿主辅助/偏离/负结论（F17 数字除外）；「不是完整 SoC」与 v17 §2.2「已结案/不重开」及 F27 一致；无单一可复算数字，按汇总行处理 | ✅ | 已实测 | ✅ 23:48 复核 |

## 详细证据（每条 3–10 行；命令/输出/引用）

### F1 — `--core2-fatal` 的三处宿主辅助 + ARM pabt 投递
- 读码：`core2boot.py:272` `e1 = e0 & ~0x10`；`:275-281` 写 CPSR=`(cpsr & ~0x1F) OR 0x17 OR 0xC0`、SPSR=cpsr、LR=pc+4、PC=0x0C；`:274` 写 `USIO 0x3008005D<-0x04`（`:221-226` 在打印路径反复补）。
- 复算：`0x912 & ~0x10 == 0x902`；0x902 解码 AP=2、dom=8、XN=0（AP 没被碰）。m31i_result.json：fault pc=60(0x3C)、cpsr=0x20000010、patched=0x902、uart_text 42 字、final_pc=14188(0x376C)。
- 独立探针：m33e 同款 200,000 条（4.3 s）读回 0x0C 的字：`ldr pc,[pc,#0x18]` → [0x2C]=0x3764；0x3764=`mov r0,lr; bl 0x0100F7F8; b 0x376C`。
- 判定：已实测+与规范一致（AP=2 URO_SRW 允许 User 取指；XN=1 任意模式拒取指；真机同样因 XN=1 走异常取向量再 fault 的锁死）。

### F2 — `--core2-svc-fw`：清 XN + CP15 c7 完成语义
- 读码：`core2boot.py:197` `WAIT_LOOPS=(0x381C,0x3834)`；`:248-251` 命中即 `CPSR|=Z` 且 `PC=address+4`；`:237-247` 在 SCTLR_NEXT 清 0x40000000 的 bit4；`:298-306` 把 SVC 改投 0x08。
- 反汇编（200k 探针）：0x381C=`mrc p15,0,apsr_nzcv,c7,c10,3`，0x3820=`bne 0x381C`；0x3834 同型用 `c7,c14,3`。
- 实测回执 `m34_result.json`：vector 模式 SVC 1104、handler 1104、dispatch 1103、wait `{14364:1}`、里程碑 9/9；direct 1175/0/1175。
- 判定：已实测+与规范一致；本次只命中 0x381C（0x3834 代码也覆盖）。

### F3 — `--core2-diag` 跳过第 16,480 条 SCTLR 写
- 读码：`run_demo.py:154-161` 定义 flag；`:187-189` 映射 `mmu='off'`；`core2boot.py:215-218` `address==SCTLR_WRITE` 时 `PC=SCTLR_NEXT`（0x020B4D48）返回；`m27a_sctlr.py:69-70` 同一做法。
- 自写探针：`SCTLR_WRITE first hit at n=16480 spin=2 pc=020B4D44`（5 s 内）；镜像 0x020B4D44=0xEE011F10、0x020B4D48=0xE12FFF1E（bx lr）。
- `m25_core1_report.md:97-104`：N=16479 可执行、N=16480 起不可执行；跳过该写后 2,000,000 条、零非 SVC 异常（m27a 输出转述）。
- 判定：已实测；「非真机语义」标注正确。

### F4 — 默认 SVC 直投（`svc_entry='lr_pc'`）
- 读码：`core2boot.py:181` 构造 SecondCore 时固定 `svc_entry='lr_pc'`；`secondcore.py:229-230` intno==2 → `target=SVC_DISPATCH=0x020B4EC4`；`:260-291` 设 SVC 模式 CPSR、SPSR、LR；`:272-274` lr_pc 时 `LR=pc`（此时 PC 已越过 SVC；让分派器 [lr-4] 读到 SVC 指令）。
- 对照：m34 vector 模式 1104 次经 0x08→0x377C（1104）/分派器 1103；m33 也确认 0x08→0x377C 链。
- 规范：真机 MMU 开、低 1MB client dom8 XN=1 → 任何异常取向量都先取指 fault；无恢复路径 → 锁死（m41 §5 仍成立；边界 10）。
- 判定：已实测+与规范一致；直投仍是显式偏离。

### F5 — cache 维护时序不等价
- 读码：`core2boot.py:248-251` 等待循环被直接跳过并置 Z；`m34_report.md:37-38` 真机会真的耗时、模拟器立即完成。
- 实测：m34 只有 1 次 wait 辅助（0x381C，约第 14,364 条），里程碑与直投 9/9 相同。
- 规范：ARMv7 cache 维护完成位需轮询；真机耗时无实测值 → 「时序不等价」属**推断**（m41 §6 也自述未在真机验证）。
- 判定：推断（分派语义等价已实测；时序不等价未在真机量）。

### F6 — 图集复用（宿主缓存）
- 自读 glyphs.bin 头：magic=`K3IIGLY0`、ver=1、entries=721、cell_bytes=4608、cell_w=24、cell_h=48、7 组配色（`colours` 7 项）、code_points [32,134]、fingerprint 含 image_sha16=1b87bf35…/renderer_digest=1f7c6a77…。
- 读码 `k3ii/ui/glyph_atlas.py:2,32-35,238-240`：条目按 (码位,前景,背景) 升序；`:221-222` reason 枚举含 missing/magic/version/header/entries/cell-size/fingerprint → fail-closed。
- 读 `atlas/REPORT-2026-12-15.md:103-110`：图集是宿主持久化缓存，不改变标注/像素（像素 721/721 格 0 差异）。
- 引用瑕疵：清单写 `E51 / E53?`；E53 是 XN 归因，与图集无关 → ⚠️ 改 E51 + 边界 12/13。

### F7 — 交班字 host_handoff
- 读码 `core2boot.py:112-142`：`host_handoff` 先读 `_u32(mu, 0xC0001FFC)`，否则挂 UC_HOOK_MEM_WRITE 捕获写值，再返回 `got['value'] or _u32(...)`（值从宿主内存读，非硬编码）。
- `:206-210`：`SPIN_LD`（0x02000424）每次 `spin+=1`；`deliver_iter=2`，`spin>=2` 时把 value 写 HANDOFF；`boot()` 默认 deliver_iter=2。
- m24：A9 ins=666,742 写 0xC0001FFC=0xA55A5AA5；第二核 ins=3 写 0xFFFFFFFF 后自旋；不投递控制组 74,997 圈；投递后 ins=300,009 过 0x02000434。
- 判定：已实测；「硬件真实时序未建模」为边界陈述。

### F8 — §3 负结论汇总行
- 逐项复核：F17（排版，除数字外结论成立）、F18（触发 0 命中）、F19（推帧 0 DPU 写）、F20（图标无位图表）、F21（事件 0 消费者）。
- 宿主/示意：F28（背屏文案固件原文/排版触发宿主、肩屏宿主、机身示意）、F29（宿主解码）、F30（键语义推测）。
- v16 §4 与入口 §5 没有把宿主行为写成固件行为。
- 判定：已实测（汇总行），无单独数字。

### F9 — E46/E47 三处更正
- 自扫镜像：`img.count(b'Fatal')==0`；`Prefech` 出现 2 次；三条格式串 @0x020B52F0（Undefined）、0x020B5320（Prefech Abort）、0x020B5348（Data Abort），均为 `... before PC-%08X!\n`（固件原文含拼写 Prefech）。
- 200k 探针/反汇编：0x3764 → bl 0x0100F7F8 → 尾跳 0x020B5278 → `add r0,pc,#0x9c` → 0x020B5320；0x3758→0x020B52F0；0x3770→0x020B5348（无错位）。
- m31i_result：fault pc=60（0x3C）；uart_text 结尾 `PC-00000040!`（LR=pc+4=0x40）。
- 判定：已实测；与 v16 §10.4/m31 §4 一致。

### F10 — E54：0x912 的 AP/XN/domain 解码
- 自算：`(0x912>>10)&3=2`；`(0x912>>5)&0xF=8`；`(0x912>>4)&1=1`；`0x912&3=2`（section），PA=0。
- 0x902 与 0x912 只差 bit4；AP 仍 2。0x502 → AP1/dom8/XN0。
- m41 §3 Part B：0x502、0x912、0xD12 在 ins=418,334 pabt@0x3C；0x902、0x012 跑满 470,000；末 PC=0x020B25E8。
- 判定：已实测+与规范一致。

### F11 — E53 的「只看 XN」等三条更正
- 位级：0x502→AP=1/dom8/XN=0（User 拒）；0x012→AP=0/dom0/XN=1（manager 放行）；0x902→AP=2/XN=0（User 放行）。
- m41_armv7_perms.py:96-104 的 48 格 = 2 DACR × 2 dom × 2 模式 × 3 AP × 2 XN；`:147-151` 5 个真核变体。
- 与 m41 §2.1/§3 表逐格对照：dom0 manager 全放行；dom8 client XN=1 全拒；AP=1 User 拒；AP=2 User OK。
- 判定：已实测+与规范一致（真机 AP=2 URO_SRW 允许 User 取指）。

### F12 — 边界 15 作废
- 读 `m41_report.md:120,126-130`、v16 §14.3 L420-429、§15.6-15 L505（划掉+E54 注）、§16 L540：边界 15 作废，只改 XN。
- 读码 `core2boot.py:272,285`：e1=e0&~0x10；输出还写明「AP 仍为 2，不涉及 AP」。
- `m41_doc_audit.py` 本轮跑：151 处命中、未解释 0（所有旧说法都已被改掉或更正块覆盖）。
- 判定：已实测+与规范一致。

### F13 — DACR 0x5555FFFF
- 自算：低 16 位 0xFFFF → dom0–7 每组 0b11=manager；高 16 位 0x5555 → dom8–15 每组 0b01=client；16 组逐项列出 = [3×8,1×8]。
- 0xFFFFFFFF 16 组全 3（全 manager），不是全 client。
- 自算 m41 §4.1 的 OR 序列（3,0xC,0x30,…,0x40000000）=0x5555FFFF。
- 判定：已实测+与规范一致。

### F14 — m31d 的 0x712/0x702 与 m31e 的 DACR
- 自算：0x712→AP=1/dom=8/XN=1；0x702→AP=1/dom=8/XN=0。
- m31d_result.json 6 行：handler_hit 0/1/0/1/0/1（Xn 对齐）——与 old 表 6 行一致，但 0x712/0x702 标签此前错。
- m31e_uc_mmu_probe.py:35-36：`mvn r0,#0`（0xE3E00000）+ `mcr p15,0,r0,c3,c0,0` 写 DACR=0xFFFFFFFF；全 manager → 全放行、无判别力。
- 判定：已实测+与规范一致。

### F15 — ITCM 开头 10 KB 零初始化栈区
- `m25_loader_report.md:1,20-22`：0x00100000–0x001027FF 是第二核 6 组异常/系统栈，用时自己写（实测 1,036 次栈帧写）。
- 同报告：装载表目的 0/10 在该区；282 静态站点 0 写/0 读；A9 3,539,094 条 0 写 0 读 0 取指（v16 E36 L28）。
- 算术：0x2800=10,240 B=10 KiB。
- 判定：已实测；E36 与 v16 §4-8 的作废一致。

### F16 — E49 崩溃根因与修复
- crashhunt REPORT §0/§3（L19-37）：uc_close × 仍在 emu_start 的 k3ii-session 线程；4/4 复现、minidump 栈、A/B 8/8 clean vs 4/4 crash；§5.3 L289-295：tests 无活线程 → 套件 2/24 触发链无证据。
- 读码：session.py:140-171 加 `_stop` + `thread_alive_after_close`、`:243-255` 分片 100,000 条/片；run_ui.py:186-200 `_close_session` → 未停则 `os._exit(0)`。
- 引用瑕：crashhunt REPORT §8 L350 明说「只给建议，本次不改业务代码」；「已修」应补引 v16 §11（E49，L246-284）。
- 判定：已实测（根因/修复）；⚠️ 引用需补。

### F17 — 四封装指令数（❌ E55 候选）
- `m22_layout_report.md:73,95,112,122,135` 写 33／46／33／35=147；`m25_draw_report.md:51-57` 写 36／47／34／36=153。
- 自写 capstone 清点（按 m25 边界，区间 [start,end)）：0x025C9744–0x025C97D4=36；0x0269F430–0x0269F4EC=47；0x0283EDF4–0x0283EE7C=34；0x02862880–0x02862910=36；合计 153。
- 末条指令/区间核对：W0 末尾 `add sp/vpop/pop/b`（0x97C4-0x97D0）；W1 末尾 pop 位 0x269F4E8；W2 末尾 pop 0x283EE78；W3 末尾 pop 0x286290C。m22 的区间在 epilogue 前截断。
- 结论「4 个全是薄封装、无排版」仍成立（m22 §2.3）；只改数字与依据。
- 判定：有错（E55 候选，低危）。

### F18 — 触发 = 宿主：100/258 全 0、正控 3,641
- 读 m25_draw_report：P1（3.5M，实际 3,499,965 条）100 个调用者树函数 + 258 个调用点全部 0；正控 0x022EC204 SVC 3,641、首命中 100,312。
- P2（1,001,820 条）：同上全 0；正控 idle 100、SVC 421。
- 算术：27+224+2+5=258；去重节点 100（L68）；4 个封装起点/draw_string/glyph_blit 都 0。
- 判定：已实测（读报告；未重跑动态窗口）。

### F19 — 推帧 = 宿主：0x026FEB30 / 0x026FEBAC / DPU 0 写
- capstone：0x026FEB30 起至 0x026FEBE0（56 条）无 `str`/`stm` → store=0；0x026FEBAC 只有一条 `b 0x272C628`。
- 读报告：0x026FEB30=单例 getter（135 BL/91 函数）；0x026FEBAC→0x0272C628=D-cache 清+无效化（100 BL/63 函数）；两者 2 层闭包 0 DPU 写。
- 动态 P1 3.5M / P2 1,001,820 条：DPU 写 0（commits=0 uploads=0 expand=0 other=0）；commit 0x2080001C 从未写；唯一已知 DPU 写入口动态命中 0/0。
- 判定：已实测。

### F20 — 图标 = 宿主：三元组 0 候选、调色板 1 处
- 自扫：字面量 0x029E399C 全镜像出现 1 次；0x0282AAC8 的 `ldr r5,[pc,#0x24C]` → 0x0282AD1C 存 0x029E399C（自读）。
- m23_icon_report:13 三类三元组搜索 0 候选（(w,h,off)/(off,w,h)/…）；:173 调色板只被 0x0282AAC8 取；:181-190 0 候选。
- m23_icon_report:5 结论「固件里没有 (w,h,offset) 尺寸表 + 连续位图」。
- 判定：已实测。

### F21 — 事件消费：13 字节 memcpy，5M 条 0 读
- v15 E24（L75）：折叠后 `memcpy(0x40080020, status, 13)`（0x02035250 = memcpy）；E25（L76）：静态 5 处「引用」是数据巧合、5,000,000 条内读 0 次。
- 脚本 `m23_r07_readers.py` / `m23_r07_sites.py` 与 v13 同口径；v15 §4 L105 再现 0 读。
- 判定：已实测（读报告；未重跑 5M 探针）。

### F22 — 按键采样 = C-Core 段不可达；24/24 可寻址
- 读 `tests/test_keypad_matrix.py:81-118`：`MATRIX_GROUPS,MATRIX_BITS=(3,24)`，`test_all_24_matrix_bits_are_addressable` 遍历 3×8，无 xfail。
- 入口-2026-12-13 §4（L145）：按键 24/24 完成、7 项；v13 §1 L53：采样 0x010026D8 在 0x01000000 段，本模拟器跑不到。
- v15 §1 L24「折叠=固件；采样=C-Core 段；事件消费=无消费者」。
- 判定：已实测。

### F23 — 116 服务槽登记者不在镜像
- 自扫 BL→0x02135628：恰 8 处（0x213b8f8、0x2140b2c、0x2140dec、0x2140e08、0x2141828、0x2141894、0x2143a48、0x2143aec），与 m22_l2_who_runs.py:20-21 CALLS 一致；字面量 0 处。
- v15 L43/L101：静态 8 处、执行 4 处；120 槽全桩填充、4 槽真登记（#17/9/8/40）；v13 E2 L107 表基 0x40A09008 每项 56 B。
- 动态执行 4 与 m22_l2_who_runs 文档一致（读脚本 docstring）。
- 判定：已实测。

### F24 — pabt 处理器打印 + `b .` 不恢复
- m31i_result：uart_text 42 字 = `C Core Prefech Abort before PC-00000040!..`；final_pc=14188=0x376C；m31i_out L6：post-fault=2227、循环点 0x376C。
- 200k 探针：0x376C=`b 0x376C`（0xEAFFFFFE 起，`b #0x376c`）；0x3764→0x3768→0x376C 路径与 m31 §3 一致。
- 算术：418,334+2,227=420,561（m31 §3 L54）。
- 判定：已实测。

### F25 — 0x3C 卡点 = XN=1（client dom8）
- 同 F10/F11：0x912 → AP=2/dom8/XN=1；m41 Part B 0x902 执行 0x3C（ins=418,334）→470,000；0x912/0xD12 pabt@0x3C；0x502 AP=1 XN=0 User 拒。
- m41 §5 L127-128：真机同样因 XN=1 fault；边界 10 仍成立。
- 判定：已实测+与规范一致。

### F26 — 自然调度/自然帧/事件驱动关闭
- v13 E1 L106：稳态 60,000,000 条内 14 站点 0 命中（自数：draw_string 1 + glyph_blit 1 + 4 调用点 + present 2 + commit + api_upload + drv_upload + pump + 键轮询 + 折叠 = 14）。
- v13 M13 L75 四独立证据；`_analysis/m14_b0_watch.py` 存在。
- 「显示任务 0 投递」在缺失项总表 E2 L87（105/106/107 整场零投递）；v13 未列此句 → 建议补引。
- 判定：已实测；⚠️ 引用需补。

### F27 — 设备中断建模不做；只投 timer IRQ 29
- 读码：`k3ii/engine/cpu.py:72` `timer_irq=29`；`:381` WFI 唤醒 `raise_irq(wake_irq)`、`:392` timer `raise_irq(self._due_irq)`；设备文件里 `raise_irq` 仅 clkctrl 的定义（无调用点来自设备）。
- 缺失项总表 E5 L90：模拟器不产生设备中断、只投 timer IRQ 29；§4 L133：选项 A 代价「高」。
- 「方向已关/不重开」：v17 §2.2 L63 与 §11 L319；**v16 §9 是五条命令、与中断无关**。
- 判定：已实测；⚠️ 引用改 v17 §2.2/§11。

### F28 — 背屏/肩屏/机身边界
- 入口 §5 L81 第 1 条；v16 §4 第 1、5、6 条（L77-85）。
- 「文案固件原文」另见入口 §1.2 L12（`固件文本库原文 63 条目录 + 回读校验`）——不是「文案是宿主」；排版/触发为宿主。
- 判定：已实测。

### F29 — 文案编码由宿主解
- 入口 §5 第 2 条 L82；v16 §4-2 L78；m22_layout_report:18,144-147。
- m22：四路判据负；258 调用点窗口 `cmp #0x40`=0、`#0x1e`=4 全同函数实参；`draw_string` 不认编码字节（实测画 5JCTRPGUU）。
- 判定：已实测。

### F30 — 键语义与采样不可达
- 入口 §5 第 2 条 L82（含「键语义（上下键、S1/S2）是推测/界面行为」）；入口 §2 三目标 L23（采样=C-Core 不可达）。
- 入口 §5 第 6 条 L86 是「07:30 目标未达成」→ **引用条号错**（⚠️）。
- v16 §4-6 L82 与 v13 §1 L24 同口径。
- 判定：已实测；⚠️ 改条号。

### F31 — 真机 cache 耗时未建模；真机未验证
- `m41_report.md:135-138`（§6）：未在真机验证；真机行为按 ARMv7 规范读法。
- v16 §13.3/§15.6-14、v17 §2.2 同口径；F5 推断同。
- 本轮外网取原文两次 10 s 超时 → 采用 m41 §1 的 Linux hwdef/QEMU 引用（二手）；位级复算已在 F10-F14 核对。
- 判定：推断（真机未验证）。

### F32 — 图集入库与 git 边界
- 实测：glyphs.bin=41,824 B；sha256=143580834659a6d5d3f9a152347d07ecb4f7df3554396ea3f8c58cfc095a5429；`git ls-files _analysis/atlas` 含 glyphs.bin 及报告/脚本。
- `git check-ignore -v _analysis/p0_image.bin _checkpoints/boot.k3s`：`.gitignore:4:*.bin` / `.gitignore:10:_checkpoints/`；`.gitignore:7:!_analysis/atlas/glyphs.bin` 放行。
- 头 entries=721 已自读；报告 §1 L24-29 同。
- 判定：已实测。

### F33 — 19/19 与当前 soak 状态
- soak REPORT §4 L56-67：旧代码 2/24 崩；E49 后 17/17（16+1）；本轮 run01/02 2/2；17+2=19；run 01/02 `tests_total=476`、475 passed/1 skipped、exit 0、372.75/373.24 s。
- 16:45 之后：23:28:45 `--resume --runs 8` → run03（23:28:45–23:34:47，362.03 s）`1 failed, 479 passed, 1 skipped`；失败为 `tests/test_soak_tool.py:86` 的 `assert data['state']=='finished'`（账本运行中是 running）。
- 归档 `ARCHIVE-2026-12-15-2328-testbug.md`（L1-27）：是本轮 23:28 新加用例的自指断言缺陷，不是引擎崩溃；`261dcb6` 修测试；23:38:47 新账本 `v17.1-supplement --runs 10`；23:45 快照 run1 ok（365.26 s），run2 在跑。
- 判定：19/19 在 16:45 成立；⚠️ 清单必须加时点、收录 testbug 与重启事实，不能写成现在时。

### F34 — 异常帧宿主投递 / SVC 直投 / diag
- v16 §10.5 L232-242、§15.6 L499-500；`core2boot.py:257-289` 的 on_intr 只在 fatal_exec 且 first intno==3 时投递（CPSR/SPSR/LR/PC 同 F1）；默认 svc_entry='lr_pc'；`run_demo.py:154-161` `--core2-diag`。
- 三句与 v16 边界 9/10、本表 F3/F4 一致。
- 判定：已实测+与规范一致。

### F35 — 保真度总边界
- v13/v15 总论；缺失项总表 §0.5/§2；v17 §2.2「已结案/不重开」；本表 F1–F34 的汇总。
- 无单一可复算数字；「不是完整 SoC」与 F27、F35 自洽；「DPU/USIO/调色板等按固件行为反推建模」在缺失项总表 L133 与推进记录有同措辞。
- 判定：已实测（汇总；无新增矛盾）。

---

（本文件为 Part D；未修改 `docs/PENTAX-K3II-保真度清单-2026-12-15.md`、`k3ii/`、`tests/`、`README` 或任何其它脚本。）

## 需修正的行（给 root 的改清单建议；我只读，不改主文件）

1. **F17（唯一 ❌ / E55 候选，低危数字）**：`33/46/33/35（合计 147）` 应为 **36/47/34/36（合计 153）**。出处：`m25_draw_report.md` §2.1（L51-57 的范围与指令数）；本轮 capstone 按同一区间逐条重数：W0 36、W1 47、W2 34、W3 36。旧数字来自 `m22_layout_report.md:73,95,112,122,135`（在 epilogue 前截断，少计 6）。**结论「4 个全是薄封装」不变**；建议把该行依据改成「m25_draw_report §2.1 + m22_layout_report §2」，数字改 36/47/34/36。
2. **F6**：`E51 / E53? 边界 12/13` 的 E53 与图集无关（E53 是 XN 归因）；改为 `E51；边界 12/13（v16 §12.6）` 并加 `atlas/REPORT-2026-12-15.md §1`。内容逐项为真。
3. **F16**：`crashhunt/REPORT-2026-12-14.md` 写于修复前，§8 明确「只给建议，本次不改业务代码」；「已修（E49）」须补引 `v16 §11`（L246-284）与 `k3ii/ui/session.py:140-171,243-255`、`run_ui.py:186-200`。根因本身有报告支撑。
4. **F26**：「显示任务 0 投递」不在 v13 E1/M13 的 14 站点里；补引 `缺失项总表` E2（L87：句柄 105/106/107 整场零投递），或删去该半句。14 站点 0 命中（E1）与 v13 原文一致。
5. **F27**：`v16 §9` 是「五条命令」，**不含中断内容**；「方向已关/不重开」在 `v17 §2.2`（L63）与 `§11`（L319），「只投 timer IRQ 29」在 `缺失项总表` E5（L90）；`§4`（L133）只是三选项、代价「高」。建议依据改成：`缺失项总表 E5/§4；v17 §2.2/§11；cpu.py:72,381-392`。
6. **F30**：`入口 §5 第 6 条` 对不上——现入口 §5 第 6 条是「07:30 目标未达成」；键语义在 §5 第 2 条（L82），采样不可达在 §2 三目标（L23）／v16 §4 第 6 条。建议改条号（内容本身一致）。
7. **F33**：19/19 是 **16:45 的时点快照**（17 次 12-14 + run01/02，soak REPORT §4）。23:28:45 起 `--resume` run03 因 23:28 新加的 `test_soak_ledger_is_self_consistent` 读运行中账本（state=running）却断言 finished → `1 failed, 479 passed, 1 skipped`（**test_failure，不是引擎崩溃**）；root 23:34-23:38 归档（`ARCHIVE-2026-12-15-2328-testbug.md`；快照 `soak_result_2026-12-15_2328_testbug.json`）、`261dcb6` 修测试、23:38:47 重开 `v17.1-supplement --runs 10`。23:45 快照：run01 ok（365.26 s）、run02 进行中。建议 F33 文字：**「截至 2026-12-15 16:45，修复后 19/19 exit 0（17+2）；23:28 加测后 run03 出现 1 次 test_failure（新加用例自指断言，非崩溃，已修并归档）；23:38 起 v17.1 新账本重跑 10 次，最终累计以 soak 收口为准」**。不要把 19/19 定死成终值。
8. 复审后还要同步：`当前入口-2026-12-15` L79「⏳ 标注项未独立复核」、L112「⏳ 待逐条复核」及清单 §5 三行（建议文字见下）。

## 已核实的关键数字回执（本轮亲手复算/复读）

| 数字 | 回执 | 怎么核的 |
|---|---|---|
| 0x912 | AP=2／dom=8／XN=1／type=2／PA=0 | 自写位运算（(>>10)&3、(>>5)&0xF、(>>4)&1） |
| 0x902 | AP=2／dom=8／XN=0（只清 XN，AP 未动） | `0x912 & ~0x10`；位运算 |
| 0x502 / 0x012 / 0x712 / 0x702 | AP1 dom8 XN0 / AP0 dom0 XN1 / AP1 dom8 XN1 / AP1 dom8 XN0 | 位运算（m31d 标错、m41 更正） |
| DACR 0x5555FFFF | dom0–7 manager（3）×8；dom8–15 client（1）×8 | 自算；另算 OR 序列=0x5555FFFF |
| DACR 0xFFFFFFFF | 16 组全 3（全 manager） | 自算 |
| 16,480 | SCTLR 写首次命中 n=16,480（pc=0x020B4D44，spin=2） | 自写 5 s 探针（只跑到 16,480） |
| 0x020B4D44 | 0xEE011F10；下一字 0xE12FFF1E（bx lr） | 自读镜像 |
| 向量表 | 0x0C→0x3764；0x10→0x3770；0x04→0x3758；0x18→0x3640；0x1C→0x3754；0x08→0x377C | 200k 低 ITCM 探针读 0x00–0x3F（4.3 s） |
| Fatal 命中 | 0（`img.count(b'Fatal')==0`）；Prefech=2 | 自扫镜像 |
| 三条固件串 | 0x020B52F0 Undefined／0x020B5320 Prefech Abort／0x020B5348 Data Abort | 自扫正则+repr |
| 0x3C/0x40 | fault pc=60=0x3C、cpsr=0x20000010、LR=pc+4=0x40、final_pc=14188=0x376C | m31i_result.json |
| 2,227 / 42 / 420,561 | post 2,227；uart 42 字符；418,334+2,227=420,561 | m31i_out.txt + m31i_result + 算术 |
| 4 封装指令数 | 36／47／34／36，合计 153（不是 33／46／33／35=147） | capstone 按 m25 §2.1 区间重数 |
| 258 / 100 / 3,641 | 27+224+2+5=258；三层去重 100；正控 SVC=3,641 | m25_draw_report L57,L68,L323,L344 |
| 120 槽／4 真登记／8 静态点 | 自扫 BL→0x02135628 恰 8 处（0x213b8f8,0x2140b2c,0x2140dec,0x2140e08,0x2141828,0x2141894,0x2143a48,0x2143aec）；4 执行/4 槽采信 v13 E2+m22_l2 | 自扫镜像+读报告 |
| 60,000,000／14 站点／0 命中 | v13 E1 原文；14 项自数=1+1+4+2+1+1+1+1+1+1 | 读 v13 L106 |
| 5,000,000／读 0 | v15 E24/E25 | 读 v15 L75-76 |
| 41,824 B／721 条／24×48 | 文件 41,824 B，sha256=1435808346…5429；头 entries=721、cell_w=24、cell_h=48、cell_bytes=4608、7 组配色 | 自读文件+json |
| 476 项 | run01/02 tests_total=476，475 passed/1 skipped；run 时长 372.75/373.24 s；summary 6m12.8s/6m13.2s | soak_result.json |
| 481 项（23:28 后） | 7ca6132 新增 5 条 soak/守卫测试 → 收集 481（ARCHIVE 记录；test_soak_tool.py:73 断言 481） | 读 ARCHIVE/test |
| 19/19 | 17（12-14：16+1）+2（12-15 run01/02）=19（截至 16:45） | soak REPORT §4 L56-67；v16 §15.4 L479 |
| 3,539,094／1,247 | tests/test_run_profiles.py:42,46、test_console_breakthrough.py:24,27 | 读测试 |
| doc audit | 151 命中／0 未解释（当前）；入口写的 130 是旧数 | 跑 m41_doc_audit.py（4 s） |
| 调色板 | 字面量 0x029E399C 全镜像 1 次；0x0282AAC8 ldr→0x0282AD1C=0x029E399C | 自扫+读字面量 |
| 0x026FEB30 store | 0（全段到 0x026FEBE0 共 56 条，无 str/stm） | capstone 计数 |
| 41,824 B 的 payload 哈希口径 | header.payload_sha256=189a1151…（解压后 3,329,582 B 的 sha）；磁盘 zlib 段（40,905 B）sha=7547c12c…；报告 §1 的 7547c12c 标成了「payload sha256」，与 header 字段同名不同义 → 建议报告注明「stored payload sha256」 | 自算 sha256（zlib.decompress 前后） |

## §5 复核状态建议改成什么文字（整节替换建议）

```markdown
## 5. 复核状态与下一步

| 项 | 状态 |
|---|---|
| F1–F35 逐条复核 | ✅ 2026-12-15 23:48 完成：`_analysis/m42_part_d_fidelity_review.md`（Part D）。引用依据对得上：✅ 28 / ⚠️ 6 / ❌ 1；逐条 verdict 见该文件主表 |
| E54（F10–F14） | ✅ 独立复核：`_analysis/m41_armv7_perms.py`（合成 48 格 + 真核 5 变体）+ 2026-12-15 23:48 位级复算一致（0x912/0x902/0x502/0x012/0x712/0x702/0x5555FFFF） |
| 待 root 修订 | F17 指令数 → 36/47/34/36=153（m25 §2.1）；F6/F16/F26/F27/F30 引用号；F33 加时点（16:45 的 19/19；23:28 续跑 testbug 归档、23:38 重启 v17.1）；把本文件结论回填「复核」列 |
| 下一步 | ① root 按 m42_part_d「需修正的行」改 F 表与复核列；② E55 候选 1 条：F17 数字（低危，结论不变）；③ 外网取 Linux hwdef/QEMU 原文（本轮超时）后升规范一级引用；④ 等 v17.1 soak 收口后更新 F33 累计口径 |
```

## 待 root 处理 / E55 候选 / 遗留

- **E55 候选（1）**：F17 的四封装指令数 33/46/33/35→36/47/34/36（合计 147→153）。是数字错（不是语义错），「全是薄封装」结论不变。建议记一个小更正或在 F17 行直接改数并注来源 m25 §2.1 + 本轮 capstone 重数。
- **root 待办**：按「需修正的行」改 F6/F16/F17/F26/F27/F30/F33 与 §5；同步「当前入口-2026-12-15」L79、L112 的 ⏳ 字样；把「复核」列填上建议标记（`✅ 23:48 复核` 等）。
- **旁证发现（非 F 行，建议另修文档）**：`m25_core1_report.md` §7.1（L164-168）的向量偏移列错位：实测 0x04→0x3758(undef)、0x0C→0x3764(pabt)、0x10→0x3770(dabt)、0x18→0x3640、0x1C→0x3754，报告写成 0x00/0x08/0x0C/0x10/0x18。v16 §10.4 的「undef→0x3758; pabt→0x3764; dabt→0x3770」正确；F1/F24 引用的 0x0C→0x3764 经 200k 探针确认。
- **旁证发现（atlas 报告措辞）**：`atlas/REPORT-2026-12-15.md:28,68` 把 `7547c12c…` 叫 payload sha256，但它 = 磁盘 zlib 段（40,905 B）sha256；header 里的 `payload_sha256` = 解压后（3,329,582 B）的 189a1151…。两者都对，只是同名异义；建议改成「stored payload sha256」。不影响 F32 的 41,824 B/721 条/入库结论。
- **遗留/限界**：① 外网 `web_fetch` 两次 10 s 超时，ARMv7 规范原文未重取（采信 m41 §1 的 Linux hwdef/QEMU 引用 + 本地位级/Unicorn 复算；真机未验证）；② 未重跑 418,334/470,000/2,000,000 条级实验（时间预算内只跑到 16,480 + 200k 探针）；③ 未重测图集性能（读报告）；④ 未在真机/硬件验证；⑤ F33 的 v17.1 soak 仍在跑，最终数待收口。
- **本轮没有改任何 k3ii/、tests/、docs/、README、其它脚本；唯一写入 = 本文件。**