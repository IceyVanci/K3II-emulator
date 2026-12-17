# m59：Status 图标补齐（v19.0 第 1 片）—— #3/#21/#24 近似图形 + #11 对角 ± 方框 → **26/26 有近似呈现**（2026-12-17 18:55–19:0x 本机）

> 设计来源：只读调研 `_analysis/m59_status_icons_design.md`（status-icon-analyst，18:38–18:55；原型 `_analysis/refs/m59_status_proto.png` sha256 `EFCA48…77FA`）。
> 基线：HEAD `96a272b`（v19.0 计划）/ 518 tests / clean。本片为 v19.0 第 1 片，**只改路线 A Status 宿主渲染**（不碰固件/基线/镜像）。

## 0. 一句话

按手册 印刷 p.10（PDF p.12）编号图补齐 Status 屏之前 3 项只列名的字段：**#3**（顶栏星标后：圆角竖片+方框+斜笔）、**#21**（右簇顶部：盾形徽章+内框）、**#24**（右簇右侧：照片+8 辐色轮）；**#11** 由裸 `±` 文本改为对角分割方框（上左 +、下右 −，无数值）；SPOT 下移 y192 给徽章让位。`STATUS_LIST_ONLY = ()` → **26/26 项有近似图形/文字**；新增像素实测守卫（不再只测常量）。测试 518→**519**（realscreen 14 passed）；status sha `cb26651370cb → efca484d9370`、select `88d332755a23 → 714bd8c72b58`；docs/images 重生成（four `15e94501457e`）。

## 1. 设计原型与迭代（含并发草稿的两处修正）

- 调研报告给出 480×320 1:1 原型：`_filter_pad` x104..130/y7..25；`_drive_badge` x341..379/y163..184（盾形徽章）+ 内框 (351,168)-(369,178)；`_custom_image_icon` x402..446/y188..223（照片白框+镜头+山形+色轮 4 线 8 辐）；`_evcomp_icon` (250,39)-(266,55) 对角 ± 方框；SPOT anchor 186→192；#14/#23 **不换位**（见 §3）。
- 根并发草稿（18:5x）曾用较挤的布局：`_filter_pad` 从 x99 起贴近星标（arc 起 x95，星标到 x93）；`_drive_icon` y154..168 **压在 ISO 框底边 y162 上**；且加装了自创中央深色方块（与 SPOT y182 重叠）、AWB 13px/闪电 +6px；`_evcomp_icon(d,250,39)` 还因新签名误把 250/39 当颜色参数 → EV 框画成红色（预览发现，`getpixel((250,39))=(250,0,0)`）。
- 采用设计原型（按调研报告 §2 坐标重写 helpers、删自创中央方块/回退 AWB 与闪电位置、EV 调用改 `_evcomp_icon(d)`）：最终 `render_status()` 与原型**逐字节相同**（sha256 前 12 `efca484d9370` / 全文 `efca484d93706acca827c11f1d6df60c685ee76a6d0268956faf1617140277fa`）；目视检查无重叠、SPOT 完整可读（徽章底 184 与 SPOT ink ~186 间留 1 行）、EV +/− 可辨。

## 2. 代码改动（k3ii/ui/realscreen.py）

| 字段 | 改动 | 像素实测（旧 → 新） |
|---|---|---|
| #3 Digital Filter/HDR Capture/Pixel Shift Resolution | 顶栏星标后 `_filter_pad(d,104,7)`：左圆角竖片（DIM 边）、方框 (113,8)-(130,23)、斜笔 + 笔尖；**只按剪影，不宣称语义** | 区 (102,5)-(132,27) non-BG **0 → 156** |
| #21 Drive Mode | 右簇顶部 `_drive_badge(d)`：横卧盾形徽章折线 (360,163)-(379,168)-(375,181)-(360,184)-(345,181)-(341,168) + 内框 (351,168)-(369,178)；原空矩形 (344,168)-(376,178) 删除；SPOT anchor (360,186)→(360,192) | 徽章顶条 (345,163)-(377,168) non-BG **0 → 32** |
| #24 Custom Image | 右簇右侧 `_custom_image_icon(d)`：白底照片框 (402,188)-(436,214)（半径 2）+ 圆镜头 (407,193)-(420,206) 与内点 + 山形三角 + 色轮中心 (437,214) r9（4 线 8 辐 + 轮心） | 区 (400,186)-(451,226) non-BG **0 → 746** |
| #11 EV Compensation/Exposure Bracketing | EV 框左上 `_evcomp_icon(d)`：(250,39)-(266,55) outline TEXT、对角 DIM、左上 +、右下 −；**不加数值**（+1.0 属 #19 闪光曝光补偿）；旧裸 `±` 文本删除 | (250,39) 旧 PANEL → **TEXT(240,240,240)** |
| `STATUS_LIST_ONLY` | `(3 项)` → **`()`**；注释/docstring 写 26/26 与映射；#14/#23 说明改为「页图编号引线与可见 SPOT 文字矛盾 → 按可见内容不换位」 | 常量断言改空 |
| AWB / 闪电 / 其它 | 保持原坐标（AWB (300,216) 14px、闪电原 polygon）；未改 Lock/Wi-Fi/电池/E-dial/ISO/RAW 等 | — |

## 3. #14/#23 不换位（读图判断，写入边界）

- 手册 印刷 p.10 编号引线：`#14` 落在左框、`#23` 落在右簇中央；但**图内右簇顶部清楚写着 `SPOT`**（AE Metering 示例值），且左框图标像对焦区/测光符号。编号与图内可见文字互相矛盾（可能手册误印，无法确认）。
- 本实现按**可见内容**归属：SPOT（AE Metering）在右簇、AF 靶框在左框；**不换位**（避免为迁就引线反而远离可见画面）。m59 文档把 m56 的「位置对调」措辞改为「引线矛盾，按可见内容归属」。

## 4. 测试

- `tests/test_ui_realscreen.py`：`test_status_drawn_field_coverage_is_honest` → `STATUS_LIST_ONLY == ()`、`drawn == 26`、6 个关键字段 in drawn；**新增** `test_status_icons_are_actually_drawn`（pixel guard）：
  - `nonbg((102,5,132,27)) >= 80`（#3，实测 156）；`nonbg((345,163,377,168)) >= 20`（#21 徽章顶条，32）；`nonbg((400,186,451,226)) >= 300`（#24，746）；`getpixel((250,39)) == TEXT`（#11 方框上沿，旧 PANEL）。
  - 阈值来自调研原型实测（报告 §4），能区分「旧空矩形/旧无图元」与新增徽章/图标；删图元会红。
- 聚焦：`pytest tests/test_ui_realscreen.py tests/test_ui_matrix_keys.py tests/test_ui_keylabels.py -q -o addopts=` → **29 passed**（14+10+5；1.94 s）；`--collect-only` → **519**（518 → 519）。

## 5. 文档 / 图片同步

- `docs/images/k3ii-realscreen-{status,panel,select,liveview,four}.png` 由 `_analysis/m54_refresh_realscreen_previews.py` 重生成：status **efca484d9370**（18,916 B）、panel `1b3f115698f8`（不变）、select **714bd8c72b58**（17,797 B；以 status 为底）、liveview `c17401466729`（不变）、four **15e94501457e**（87,649 B）。
- README：顶部 v19.0 行补 m59；§0.5.2 标题 m45→m59、Status 行改 26/26 + m59 说明、加 m59 bullet；测试数 518→**519**。入口 2026-12-17：§1/§4/§5/§6/§8 同步；m53/m56/m51/m54 报告加追记；推进-v19.0 §2。
- `_analysis/m59_status_icons_design.md`（设计调研，19:55 交付）随本片提交。

## 6. 门禁（m59 后）

- 19:00:5x `sandbox_gate.py --fast` → **四项全通过 32.2 s**（verify_all 20.4 s / verify_lv 11.0 s / consistency 0.8 s）；`consistency_check` 一致（入口/README 519；源文件 def 505）；`m41_doc_audit` 162/162/0；collect **519**。
- 一致性/文档审计：见提交前复测。全量 519（m60 后或本片收尾）见 §8。

## 7. 诚实边界

- #3/#21/#24/#11 全是**照手册小图的剪影近似**：#3 语义（画板/叠帧/滤镜笔）无法确认，只按可见形状；#21 徽章简化为 6 顶点+内框；#24 照片/色轮为意译近似；#11 方框无数值。不是像素级、不是固件像素、不是真机截图。
- 26/26 = **有近似图形/文字呈现**，不等于逐字段像素复刻；#14/#23 归属按可见内容（手册引线矛盾未解）；#6 SR ON 仅文字、#7 电池/其余照旧近似。
- 未改 `wb_fine` 写法、EV 框左侧第 4 个 e-dial 弧线（仍缺）、Control Panel 索引格版式（留 m62 可选）。

## 8. 下一步

- 继续 **m60：Playback 轻量屏组**（设计调研 `m59_playback_design.md` 进行中：PLAY 宿主演示键 + Playback Info Display selection 5 项 + Histogram Display 14 字段；回放画面占位）；见 v19.0 计划。
