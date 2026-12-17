# v20.0 m65–m68 只读 diff 复核（diff-reviewer）

> 时间：2026-12-18 03:41–03:56 本机；仓库 `F:\gfx100s-emulator\pentax`；HEAD `b536c6d`；工作树仅有 root 的未跟踪 `_analysis/soak/e63/`。唯一写入：本文件。未改 tracked 文件；未跑全量 gate（soak e63 在跑）。仅轻量只读：`pytest --collect-only`（0.19 s）、单跑 hardened host_fwstate 测试（1.43 s）、内存内 BFS/旧代码复算、sha/链接/计数核对。
> 未复核：全量/verify/doc audit/consistency 未重跑；m68 的 CUA/Win32 点击未重放（只核日志、报告、帧与截图）。

## 0. 结论

**阻断（必须修，1 项）**
- **M-1（文档自相矛盾/旧数字，审计文档）**：m66 更正后的 `docs/PENTAX-K3II-审计文档-2026-12-17.md` 未随 m67/m68 再同步，留下 7 处与当前事实冲突的旧断言：①R7 `:214`、§6-9 `:149`、头部 6 `:16` 仍写「无 Windows 字体会 1 failed, 24 passed / 会失败 / 需条件化」，而 m67 已把它条件化（`tests/test_ui_realscreen.py:271`），m67 报告实测无字体 **27 passed**（`m67_evidence_hardening.md:16-17`）；②§7-B `:171` 期望仍是「529 passed,1 skipped … ~372 s；四项 ~405 s」，实际 m67 全量 **532 passed, 0 skipped, 453.73 s；四项 491.6 s**（`m67_gate_full_532.txt`），且同文件 `:14/:57/:115` 已写 532/0 skipped → 自相矛盾；③§10.3 `:280` 仍列「CUA 实点 Playback、验证硬化 m67」为待办；④§0 行10 `:34` 未完成清单仍列「CUA 实点 Playback 键、m59–m62 独立复审」；⑤§4 `:97` 仍 `15 个` 图（现 16，§10.2 自己又加 m68 新图）、`:96` `25 条`（现 27）；⑥§6-8 `:148` 仍称 v19 11 键/Playback 无真实鼠标证据（未提 m68 已补）；⑦§8 R7 待办「需条件化/内置字体」与 m67 已条件化不一致。→ 建议加「m67/m68 追改」块并改 §4/§6-9/§7-B/§8 R7/§10.3；否则审计员按 §7-B 复跑会看到与期望不同的数字、按 R7 复跑看到与文档相反的结果。

**应修（3 项）**
- **S-1（A4 实点覆盖缺口 + 措辞）**：`m68_playback_clicks.md:4` 的「从 status 到 Playback 全页组的状态转移全部与设计一致」+「11 键全覆盖」仅有**按键级**成立。日志 AFTER 页只有 **15/16**：`pb_detail_p2` 从未出现在 BEFORE/AFTER；`4WL` 三次点击均为 pb_detail_movie no-op（03:37:05）或 Histogram 切页（03:37:44/47），**从未在 selection 浮层里移高亮**；**Detailed Still 翻页（4WR p1→p2 / 4WL p2→p1）完全未实点**。计划 A4 的「至少覆盖 … 4WL/4WR 移高亮/翻页/切 Histogram」未完全达成，§4 `:77-78`「仍没做的」也未列这两项。建议补 4WL 在 select1→select0、4WR 在 pb_detail_p1→p2、4WL→p1 的点击，或在报告明确写「按键级全覆盖；未测：4WL 移高亮、Still 翻页」并把「全部」限定。另 `:17`「16 个可达画面」实际是构造了 16 个 hash 表、visited 15。
- **S-2（入口/README v20 状态过期）**：`README.md:7` 尾部仍「自主长程计划 v20.0 …（审计整改；待 T0）」；`docs/PENTAX-K3II-当前入口-2026-12-17.md:8` 仍「规划已落盘，未启动，T0 待口令」——但 T0=03:14:10 已执行、m65–m68 已完成（这两文件都被 m65/m67 改过测试数，却未改状态句；README 顶部也无 v20 进展段）。建议补一行 v20 状态/链接（至少「执行中，m65–m68 见推进-v20.0」），或留给 A6 收口时统一改并先消掉「待 T0」。
- **S-3（m68「run_ui exit 1」归因无证据）**：`m68_playback_clicks.md:76` 写「shell 报 exit 1（PowerShell 把 unicorn 的 stderr deprecation WARNING 包成 NativeCommandError）——不是崩溃；无 python 残留」——**没有留存 job 输出/日志**，仓库找不到 m68 的 run_ui 日志；正常 Tk 关闭路径 `run_ui.main` 返回 0（`run_ui.py:212-216`、`_close_session`），且已有 m48 gate 日志可证 PowerShell 会把 stderr warning 包成 NativeCommandError（故归因合理但只是推断）。建议写「未留日志；归因推断为…；python 0 + 窗口已关与正常关闭一致」而非定论，并附 job 输出（若有）。附：03:38 的 M1 重放序列无点击日志，仅有 `frame_realscreen.png` sha `9d1aaa014981`（22298 B，mtime 03:38:21）与截图，**末态**可证，**取消路径本身**靠报告叙述。

**可选（不阻断）**
- **N-1（字体 guard 的“静默通过”）**：`tests/test_ui_realscreen.py:271` 只在 `f7.path` 是 str 时断言 ≤100px；fallback 下该断言被跳过但整条 test **静默 PASS**（m67 自己写「降级仍是降级…不验证 100px 版式」——诚实；但 CI 读者/审计员只看到 27 passed 不会知道版式未验）。建议 fallback 分支 `pytest.skip("无 Windows 字体，100px 版式未验证")` 或至少 warning；当前不算「把未验证当通过」的夸述，但可更醒目。
- **N-2（BFS 阈值）**：`test_playback_caption_matches_state_for_all_reachable_states:702` 只断言 `len(seen) >= 3000`（实际 3720），且只比较 caption 字符串、不调 `capture()` 的 info；具体回归测试 `:685` 补了 info（detail_kind/fields_drawn/fields_on_page）。可留；如要更硬可断言 3720 或封面（但会脆）。
- **N-3（m66 报告行数）**：`m66_audit_corrections.md:5`「270→281 行」实际 `git show daa03d1` 审计文档 **269** 行、m66 后 280、HEAD 281（`splitlines`）；应为 269→280。
- **N-4（小措辞）**：审计文档 `:25` 仍「`--fast` 36.8 s 四绿」旧说法（其它处已改「三项 OK + pytest SKIP」）；`:96` 的 `25 条` 是快照时点值但未标快照。可留。

## 1. 证据清单（命令输出）

```text
pytest --collect-only -q -o addopts= -p no:cacheprovider  →  532 tests collected in 0.19s
def test_ 计数：test_ui_realscreen.py 27 / test_ui_matrix_keys.py 10 / test_ui_keylabels.py 5（=42）
git rev-list --count d37dd26^..1a87b45 → 26；..c6e5e58 → 27；tracked：92c0470 3782、36878c2 3803、1a87b45 3805、c6e5e58 3806；diff 92c0470..36878c2 A21 M15。
def test_ 计数（git grep）：daa03d1 516、1a87b45 516、63336bf 518、fb7718a 518、b536c6d 518。
审计文档行数：daa03d1 269 / 63336bf 280 / fb7718a 280 / b536c6d 281（m66 报告写 270→281）。
新代码序列 PLAY,KEY8F,4WR,4WOK,KEY91,KEY8F,KEY8F：old page=pb_detail kind=movie caption==STILL True / MOVIE False；new caption==STILL False / MOVIE True。
BFS(11 键, 8 元组含 caption)：new 3720 状态 / movie_detail 60 / bad 0；去 caption 投影亦 3720（caption 已由状态决定）。old 5460 / 120 / bad 60 / 去 caption 5400（5400+60=5460）。
old PLAY 退出后 _pb_detail_kind==movie（残留）；new ==still。
S1 真断言单跑：pytest tests/test_host_fwstate.py::test_key_status_is_written_by_firmware_fold -q → 1 passed in 1.43s。
AST imports(realscreen)：['PIL','math','os','pathlib','sys']（无 unicorn/machine/kii）。
m67_gate_full_532.txt：pytest 全量 455.1s / “532 passed, 1 warning in 453.73s (0:07:33)” / “pytest AV 噪声…：148 行” / verify_all 23.2 / verify_lv 12.4 / consistency 1.0 / 全部通过 491.6 秒。
m68 click log：click 行 32、guard=OK 32、SKIP 0；11 键计数 4WL3 4WOK4 4WR6 AF1 KEY8F8 KEY90 1 KEY91 1 LIVE2 PLAY4 S1 1 S2 1；AFTER page/sha 与现 16 页 render 全符（mismatch 0）；32 行报告表与日志 time/key/coord/before/after 全等；before==上一 AFTER 违例 0。
m68 visited AFTER 页：15 个（缺 pb_detail_p2）；4WL 仅 03:37:05 no-op + 03:37:44/47 Histogram（无 select 移高亮）。
docs/images 对账：status efca484d9370/18916、select 714bd8c72b58/17797、panel 1b3f115698f8/21924、liveview c17401466729/16539、four 15e94501457e/87649、window 9847f01570b0/32362、pb-* 与 §10.2 全 15 个一致；m68 新图 06ad0df0fe24/52536 B/1267×572；共 16 图。frame_realscreen.png 22298 B sha 9d1aaa014981 mtime 03:38:21（重放末态）。
链接：审计文档 16、对照复核 2、v20 计划 11、m65 2、m66 1、m68 2 条本地链接，missing 0。
AV：e60/e61 各 3 run av_noise_lines [148,148,148]；e62 run_01.stderr.log 557,502 B / 124 条；e62 soak_result.json 不在 _analysis/soak/e62（存档在 refs）。
```

主要文件定位：`k3ii/ui/realscreen.py` m65 修改 `:1278-1284`（KEY8F 取消按 `_pb_detail_kind` 选 `CAPTION_PB_DETAIL_MOVIE`）、`:1294-1296`（4WOK 非 Detailed 清 kind）、`:1339`（PLAY 退出清 kind）；`tests/test_ui_realscreen.py:685` 新回归、`:702` BFS、`:79-95` AST、`:259-278` wrap guard；`tests/test_host_fwstate.py:113-125` S1 真断言；`_analysis/check_all.py:34-36,67-70` AV 计数；m65/m66/m67/m68 报告与 `m68_click_log.md`。

## 2. 逐条核查 verdict

1. **M1 修复正确 / 两条新测真红绿 / BFS 3720 合理 — OK**。修复只在取消分支按 kind 选 caption，并清 kind 残留；`_render` 与 KEY91 未动。旧代码复算：capture-级别状态 `page=pb_detail, kind=movie` 时 caption 仍 Still → 新回归首断言即红；旧 BFS bad=60 → 新 BFS `assert not bad` 红。新代码 3720/60/0 复现；去 caption 投影 3720 说明 caption 已由状态唯一决定，数字合理；旧 5460（5400 语义+60 错 caption）→ 3720（清理 1680 个 movie 残留状态）说法成立。BFS 覆盖 11 键全部状态且 attrs 覆盖所有可变实例字段。
2. **审计文档更正新错误/矛盾/旧数字 — 问题（M-1，见上）**；更正方向（30→26、clean-clone commit、skip 归因、C14/C19 部分成立、C20/C21 范围、AV、D9、R1/R3/R7 意图）本身与事实相符（数字复核通过）；但 m67/m68 后未追改 7 处 → 自相矛盾。链接全部有效；无断链。
3. **m67 skip→S1 真断言 / 字体 guard / AV 计数 / AST — 基本 OK**。skip 改了真断言（`:113-125`：预置 `collapse(2)` 后 before bit4=1，按 S1 后 `collapse(3)` 后 bit4=0 且其它位不变，无 skip），单跑 1 passed（1.43 s）；文件已无此 skip。字体 guard 属诚实条件化（报告明确「降级仍是降级」），但 fallback 静默 PASS/N-1；**审计文档仍写「会失败」= M-1**。AV：`count_av_noise` 对 stdout+stderr 合并文本计数 `Windows fatal exception: access violation`，成功时打印且不参与通过判定；gate 日志 148 行与 e60/e61 一致（e62 124），未见重复计/漏计问题。AST：严格白名单+禁用集，`ast.walk` 覆盖函数内 import，当前 mods 精确为 PIL/math/os/pathlib/sys；未覆盖动态 `__import__`（可留，属静态检查本意）。
4. **m68 日志/报告一致性 — 数字 OK，覆盖有缺口（S-1）**。32/32 guard=OK、0 SKIP、11 键、before/after 表与日志全等（我逐行对 32 行：time/key/坐标/before/after 全等；状态链一致；AFTER sha 与当前 16 渲染表全中）；「Movies 单页 no-op」「Histogram 4WR/4WL 都切」「DISP 三态」「LIVE 进出」「PLAY 进出」均有日志行。截图确实见 `Playback Mode（Detailed Information Display · Movies）` caption + Movies HUD（10'10"、FHD、30p 等）+ Movies 28 项文案 → **末态印证 M1 修复**；`frame_realscreen.png` sha 与其后 03:38:21 一致。**但** p2 未访问、4WL 移高亮与 Still 翻页未实点，「全部」与「11 键全覆盖」宜限定（S-1）；`run_ui exit1` 归因未留证（S-3）。
5. **漏掉的 must 项**：A1–A3 的完成判据均有实测/脚本/日志（不再重跑全量）；A4 只在「按键级」满足，行为覆盖漏 2 项（S-1）。未见伪造或与日志冲突的 m68 数字；唯一无法独立复核的是 CUA 交互叙述（default click 无效/systemInput 超时/exit1 归因）与 03:38 重放序列。

## 3. 已验证 OK 列表（可直接引用）

- 532 collected；`--collect-only` 0.19 s；`def test_` 518（+14 参数化）= 532；README/入口首个 `**N 项**` 均 532（m65 同步对）。
- M1 修复的代码点/回归/旧红新绿/BFS 3720 全部复算成立（见 §1 输出）；旧 5460/120/60 与 m65 报告一致。
- m65–m68 报告与 gate 日志数字：532 passed, 0 skipped, 1 warning, 453.73 s；四项 491.6 s；AV 148；verify_all 23.2 / verify_lv 12.4 / consistency 1.0；`m67_fast_gate.txt`/`m65_fast_gate.txt` 存在。
- 审计文档主要更正：commit 26/27、tracked 3805=3803+2→3807/3808、+21、e60/e61 AV 148、e62 124/557502、test def 516（快照）；链接 0 缺失；m68 新图 sha/大小/尺寸与 §10.2 相符；15 张旧图 sha/size 全对。
- m68：32 click 行、32 guard OK、0 SKIP、11 键覆盖（计数见 §1）、32 行报告表与日志全等、32 条 AFTER sha 全中、状态链 0 违例、M1 截图存在（06ad0df0fe24, 1267×572）且内容为 Movies 画面+Movies caption、frame sha 9d1aaa014981 @03:38:21。
- 旧文案清理：grep 只剩 realscreen.py:105 历史注「m60 时曾为 stub」（明确 historical，可留）；README `:309` / 入口 §5-1 已把 blanket「不碰 Cpu」限定为渲染模块 + 整条路径说明。Reference: `m66_audit_corrections.md:19-23`。
- 未跑（如实）：全量 gate、verify_evening、doc audit、consistency、selfcheck/demo、CUA 实点重放。本轮仅确认 m67 gate log 文件本身；未独立复跑。

