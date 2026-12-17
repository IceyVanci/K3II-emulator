# PENTAX K-3 II 固件模拟器 · 收口 v19.0（2026-12-17 晚场）

> 执行窗口：**2026-12-17 18:36 新 goal「继续持续自主推进项目」启动 → 2026-12-17 20:03 用户要求「对当前任务步骤进行收尾」**（本机 `Get-Date`；无固定截止时刻）。本步完成 m59–m62 四片、m64 clean-clone、全量 530 + verify_evening；soak e62 于 20:02:08 在 run 1 中断（见 §1/§3）。
> 计划：[自主推进计划 v19.0](PENTAX-K3II-自主推进计划-v19.0-2026-12-17.md)；记录：[自主推进-v19.0](PENTAX-K3II-自主推进-v19.0-2026-12-17.md)；入口：[当前入口-2026-12-17](PENTAX-K3II-当前入口-2026-12-17.md)（v18.0 早场 + v19.0 晚场同页）。
> 上一轮收口：[v18.0（早场）](PENTAX-K3II-收口-v18.0-2026-12-17.md)。全部数字本机实测并标时点。
> 供审计文档：[PENTAX-K3II-审计文档-2026-12-17](PENTAX-K3II-审计文档-2026-12-17.md)（2026-12-17 23:38 快照；声明台账/证据索引/复核命令/未完成项）。

## 0. 一句话

v19.0 在 v18.0（四屏 Status/Control Panel/selection/Live View + 518 tests）之上完成 **4 片连续推进**：**m59** Status 补 #3/#21/#24 → **26/26** 有近似呈现（`STATUS_LIST_ONLY=()`、#11 对角 ± 方框、pixel guard）；**m60** 新增 **Playback 组**（11 键 2 行含 PLAY 宿主演示键 + 5 项 selection 浮层 + Histogram Brightness/RGB + Standard/None + Detailed stub）；**m61** Detailed **Still 两页 46 项**（p1 1–38 + Page2 43–50；`DETAILED_ITEMS` 50 原文 golden；4WL/4WR 翻页）；**m62** Detailed **Movies 28 项**（含 39–42；KEY91 仅 Detailed 页切 Still↔Movies 宿主示例）→ **50 字段并集闭环**。测试 **518 → 530**；最终全量 **529 passed, 1 skipped / 371.90 s**、`check_all` 404.8 s；`verify_evening` 16 OK；soak e62 **未完成**（用户 20:01 要求收尾，20:02:08 中断于 run 1，0/3；已存档 `_analysis/refs/soak_e62_aborted_2002/`）；clean-clone **通过**（3805 文件；selfcheck 4 源 OK、聚焦 40 passed、`--fast` 36.8 s 四绿、demo exit 0）。路线 A 从「四屏」扩为「四屏 + Playback 组（8 个渲染页）」；全部仍为**宿主 PIL 近似示意**（回放照片为占位；手册示例值；非固件像素、非真机截图）。

---

## 1. 时间线（本机时钟）

| 时刻 | 事件 |
|---|---|
| 18:36:03 | 新 goal（id `goal-8977eb7a…`）「继续持续自主推进项目」；复核 HEAD `92c0470`/clean/518；18:37 `--fast` 46.1 s 四绿 |
| 18:38–18:55 | 只读设计调研派工（Agent Teams）：`status-icon-analyst` → `m59_status_icons_design.md`（原型 `m59_status_proto.png`）；`playback-designer` → `m59_playback_design.md`（18:38–19:04，165 行） |
| 18:39 | v19.0 计划落盘 + 推进记录/入口/README 挂链；提交 `96a272b` |
| 18:55–19:01 | **m59** Status 图标补齐（#3/#21/#24 近似 + #11 方框 → 26/26、`STATUS_LIST_ONLY=()`、pixel guard）；测试 518→519；`--fast` 32.2 s；提交 `3c73e69` |
| 19:04–19:14 | **m60** Playback 组（11 键条 + PLAY 宿主演示键 + 5 项 selection 浮层 + Histogram Brightness/RGB + Standard/None + Detailed stub）；测试 519→525；`--fast` 32.2 s；提交 `f310b93` |
| 19:14:12–19:20:40 | m60 后全量 525：**524 passed, 1 skipped / 367.32 s**；`check_all` 399.7 s；提交 `f774b3a` |
| 19:22–19:32 | **m61** Detailed Still 两页（p1 1–38 + Page2 43–50 = 46 项；`DETAILED_ITEMS` 50 golden/并集；4WL/4WR 翻页；stub 删除）；测试 525→528；`--fast` 31.8 s；提交 `0289ce5` |
| 19:32:31–19:39:11 | m61 后全量 528：**527 passed, 1 skipped / 366.96 s**；`check_all` 399.4 s；提交 `30aae8d` |
| 19:40–19:46 | **m62** Detailed Movies 28 项（含 39–42）+ KEY91 Still/Movies 宿主示例切换（仅 Detailed 页）→ 并集 50 闭环；测试 528→530；`--fast` 32.1 s；提交 `6902ee2` |
| 19:46:38–19:53:22 | m62 后全量 530：**529 passed, 1 skipped / 371.90 s**；`check_all` 404.8 s；随后 `verify_evening` **16 OK / 0 FAIL**（19:55:38）；doc audit 162/162/0；selfcheck 4 源 OK；demo --fast 0；提交 `36878c2`（19:56） |
| 19:58–19:59:42 | **clean-clone 复核（m64）**：`git archive HEAD`（`36878c2`）3803 tracked + 2 ignored 资产 = 3805 文件 → 副本内 selfcheck 4 源 OK / 聚焦 40 passed / `--fast` 36.8 s 四绿 / demo exit 0；清理 clone（`m64_clean_clone_v19.md`） |
| 19:56:51–20:02:08 | **soak e62**（v19 最终代码 `36878c2`，530）：run1 进行中；**20:01 用户要求对当前步骤收尾 → 20:02:08 job 停止（0/3 完成，state running；无 python 残留）**；目录移 `_analysis/refs/soak_e62_aborted_2002/` 存档，不作为稳定性已验证据 |
| 20:02–20:0x | 收口文档/入口/README/计划/记录定稿（本文件 + m64 + 提交清单）；向用户汇报进度与下一步方向；soak e62 建议下轮续跑 |

---

## 2. 交付清单（m59–m62）

| 片 | 内容 | 关键实测 |
|---|---|---|
| **m59** | Status 图标补齐：按手册 印刷 p.10（PDF p.12）编号图补 #3（星标后圆角竖片+方框+斜笔，x104..130/y7..25）、#21（右簇顶部盾形徽章+内框，x341..379/y163..184）、#24（右侧照片+8 辐色轮，x402..446/y188..223）；#11 EV 框左上改对角分割 ± 方框（无数值）；SPOT 下移 192；`STATUS_LIST_ONLY = ()` → **26/26**；#14/#23 不换位（页图编号引线与可见 SPOT 矛盾→按可见内容） | pixel guard：#3 0→156、#21 顶条 0→32、#24 0→746；`render_status()` 与设计原型逐字节同（`efca484d9370`）；测试 518→519；`m59_status_icons.md` |
| **m60** | Playback 组（手册 印刷 p.14–15/PDF p.16–17）：键条 **11 键 2 行** = 6 直读 + LIVE + **PLAY（宿主演示键）** + 4WL/4WR/4WOK；PLAY 进出回原页；Playback 内 KEY8F 开/关 **5 项 selection 浮层**（标题随高亮；4WL/4WR 移、4WOK 确认、DISP 取消）；`render_pb_standard/none/select/hist(bright|rgb)/detail_stub`；Histogram 14 字段原文；**回放画面全部占位** | 测试 519→525；全量 524 passed/367.32 s；11 键窗口截图 `9847f01570b0`；`m60_playback.md` |
| **m61** | Detailed Information Display · **Still**：`render_pb_detail(part=1|2)`；p1 1–38（38 项）+ Page 2 43–50（8 项）+ 回显 1,2,3,5,6,7,8 = **46 项**；`DETAILED_ITEMS` **50 字段原文 golden**；`DETAILED_STILL_P1_IDS/PAGE2_IDS/STILL_IDS(46)/MOVIE_IDS(28)`；4WL/4WR 翻页（边界 no-op；确认/进入重置 p1）；`fields_drawn=46, fields_total=50, detail_pages=2` | 测试 525→528；全量 527 passed/366.96 s；图 `pb-detail-p1.png` `c671b4042398`、`p2` `8aeb86f6971b`；`m61_detailed_still.md` |
| **m62** | Detailed Information Display · **Movies**：`render_pb_detail_movie()` 28 项（无 2,10,11,12,18,20,23,27,28,30–34；摄像机图标、`10'10"`、1/125 F8.0 SR 麦克风 AUTO L R、ISO 1600 ±0.0 测光图标、5000K WB G1A1 55.0mm、Movie FHD 30p 两个 AUTO 图标、date/time）；**KEY91 仅 Detailed 页**切 Still↔Movies 宿主示例（0x21 未定名，非真机切媒体键）；Movies 单页不翻；`detail_kind`；`movies_implemented=True`；**并集 50 闭环** | 测试 528→530；全量 529 passed/371.90 s；verify_evening 16 OK；图 `pb-detail-movie.png` `9d1aaa014981`；合图 `0a2d0bfd09bd`；`m62_detailed_movies.md` |

### 复现（最终）
```powershell
$PY = "C:\Users\16454\AppData\Local\Programs\Python\Python313\python.exe"
Set-Location F:\gfx100s-emulator\pentax
& $PY -u _analysis\sandbox_gate.py                # 全量 530（~7 min）
& $PY -u _analysis\sandbox_gate.py --fast         # 四绿（~32 s；本会话沙箱）
& $PY -u _analysis\verify_evening.py              # 9 段 16 项（带 shim 环境）
& $PY -u run_ui.py --realscreen                   # 四屏 + Playback 组：DISP 三态；LIVE；PLAY/DISP/4WL/4WR/4WOK/KEY91
& $PY -u _analysis\soak\soak_pytest.py --runs 3 --out _analysis/soak/e62 --label e62-v19-final
```

---

## 3. 最终实测（2026-12-17 19:46–20:1x）

| 项 | 值 | 证据 |
|---|---|---|
| 全量 530（m62 后） | **529 passed, 1 skipped, 1 warning in 371.90 s**；verify_all 20.3 s；verify_lv 11.0 s；consistency 0.7 s → **四项全通过 404.8 s**（19:53:22） | `m62_gate_full_530_1947.txt` |
| `verify_evening`（m62 后） | **16×[OK]，0 FAIL；全部通过**（19:53:38–19:55:38） | `m62_verify_evening_1954.txt` |
| 快速门禁 | `--fast` **32.1 s 四绿**（19:46:13） | 推进 §5 |
| doc audit / selfcheck / demo | 162/162/**0**；4 源 OK；exit 0（19:55:4x） | 终检记录 |
| 测试数 | **530**（realscreen 25 + matrix 10 + keylabels 5 + 其余；源 def 516）；轨迹 518（v18.0）→519（m59）→525（m60）→528（m61）→**530**（m62） | collect |
| 冻结基线 / 镜像 | 3,539,094 / 1,247 / 37 / 0 / `Root` 未动；镜像 sha `1B87BF35…14CFC` 未改 | verify_all / 未动镜像 |
| soak e62（最终代码 36878c2） | **未完成/被中断**（用户 20:01 要求收尾；20:02:08 停止于 run 1，0/3；非测试失败/非崩溃——仅人为停止；e62 存档 `_analysis/refs/soak_e62_aborted_2002/`，下轮可续） | 中断记录；v19 稳定性证据以全量 530（529 passed/371.90 s）+ verify_evening 16 OK 为准 |
| clean-clone（m64） | **通过**：`git archive HEAD`（`36878c2`）→ 3805 文件（3803 tracked + 2 ignored 资产）；副本内 selfcheck 4 源 OK、聚焦 40 passed（2.93 s）、`--fast` **36.8 s 四绿**（verify_all 23.7 / verify_lv 12.0 / consistency 1.2）、demo exit 0（19:58–19:59:42） | `m64_clean_clone_v19.md` |
| 图（Playback 组） | 8 屏：select `9b62343de719`、hist `051110fed42b`、hist-rgb `d886b4ae634d`、detail-p1 `c671b4042398`、detail-p2 `8aeb86f6971b`、detail-movie `9d1aaa014981`、standard `77141e4fd550`、none `556bde01195f`；合图 `k3ii-realscreen-playback.png` `0a2d0bfd09bd`（1472×1086）；window 11 键 `9847f01570b0`；status `efca484d9370`、select `714bd8c72b58`、four `15e94501457e`、panel `1b3f115698f8`、liveview `c17401466729` | `docs/images` |
| git | 工作树干净；提交链见 §5 | `git log` |

---

## 4. 诚实边界（v19.0 新增/更新；完整边界见 [当前入口-12-17](PENTAX-K3II-当前入口-2026-12-17.md) §5）

1. **路线 A 仍是宿主 PIL 近似示意**：字段/选项名与示例值来自官方英文手册；图标为剪影/自绘近似；**非固件像素、非真机截图**；不碰固件代码/镜像/冻结基线。
2. **Playback 组**：回放照片无来源 → 所有画面为 `PLAYBACK IMAGE · placeholder (host drawn · no captured image)`；**不是已拍图像/不是手册照片/不是相机输入**。
3. **PLAY** 是宿主演示键（不是真机 Playback(3) 键；不进 `MATRIX_LABELS`/`KEY_MODES`，不走固件）；`4WL/4WR/4WOK` 是已有矩阵键（真实采样）但 ◀/▶/OK 是宿主演示语义；Playback 内 `DISP/KEY8F` 开/关浮层是宿主演示 INFO(G)（DISP↔INFO 未证实）；selection C/D/E 用 4WL/4WR/4WOK 模拟，非真机按键或固件行为。
4. **KEY91 切 Still/Movies**：仅 Detailed 页的**宿主示例**（0x21 仍未定名；真机按媒体类型自动）；Movies 单页不翻；4WL/4WR 翻页是对手册 ▲▼ 的读图推断（宿主动作）。
5. **Detailed 字段**：50 字段 = Still p1 38 + Page2 8 + Movies 28 的**并集**（重叠 24 + Movies 新 39–42；三组并集 1..50），**不是一屏 50 项**；#37 只画 7 行「图标+±0」不画 7 个参数名；#48 的 `123456` 含义未知原样示例；`P/SHIFT` 小字据页图（图例未单列）；所有图标（摄像机、麦克风、AUTO 图标、SVG 等）不能逐像素确认。
6. **Histogram**：14 字段原文，但直方图是**示意柱**（非测量/非真实亮度分布）；RGB 的 R/G/B 颜色是宿主提示（手册灰度）；亮度/RGB 切换与 4WL/4WR 也是宿主演示。
7. **Status**：26/26 = 有近似图形/文字；#3 只能确认剪影（语义不确定）；#21/#24/#11 为近似；#14/#23 按可见 SPOT 内容归属（页图编号引线矛盾未解）。
8. 沙箱：workspace-write 会话下 pytest 需 `sandbox_gate.py`（垫片+工作区 TEMP）；普通环境直接 pytest。

---

## 5. 提交清单（v19.0，18:36 起）

- `96a272b` v19.0 计划（18:39）
- `3c73e69` m59 Status 图标补齐 → 26/26（19:01）
- `f310b93` m60 Playback 组（19:14）；`f774b3a` m60 全量终检 525 → 524 passed, 1 skipped/367.32 s（19:21）
- `0289ce5` m61 Detailed Still 两页 46 项（19:32）；`30aae8d` m61 全量终检 528 → 527 passed, 1 skipped/366.96 s（19:39）
- `6902ee2` m62 Detailed Movies 28 项 + KEY91 切换 → 并集 50 闭环（19:46）；`36878c2` m62 全量终检 530 → 529 passed, 1 skipped/371.90 s + verify 16 OK（19:56）
- 本收尾提交：m64 clean-clone 报告 + 收口 v19.0 + 入口/README/计划/推进记录（20:0x）

---

## 6. 遗留 / 下一步

- **最大可选打磨**：Control Panel 按手册 A 模式真版式（3 套模式非等格；当前为 28 项字段索引格）；竖直版式状态屏/控制面板；Electronic Level / Electronic Compass / Display Off 画面（selection 仅显示，未实现选择与选项页）。
- **Playback 可选**：Playback 入口替代（真机 Playback(3) 键无固件名）；KEY91 示例切换 vs 独立 Movies 页；Standard/None 的更细字段（手册无编号表）；Histogram 颜色/柱更贴近页面（仍非测量）。
- **其它小打磨**：Live View HUD 位置、`wb_fine` 写法、CUA 真鼠标实点复核 Playback 键（m63 可选；探针需按 11 键/Playback 页新写）。
- 不重开：0x91/0x21 定名、DISP↔INFO、P0/排版/触发/推帧/采样/消费/设备中断建模/cache 时序（见 v18.0 收口与入口）。