# m59 Status 图标补齐设计（只读调研，2026-12-17 18:38–18:5x）

> 基线：HEAD 92c0470，git clean，518 tests。本轮只读（未改源码/测试/既有文档）；临时放大与原型只在 gitignored `_analysis/refs/m59_*`，本报告是唯一新增文件。
> 证据：PDF p.12 重渲染（PyMuPDF z=18–24）+ 既有 hi 裁剪；`k3ii/ui/realscreen.py:188-266`、`tests/test_ui_realscreen.py:260-277`；m47 §3.4 / m53 / m55 §1 / m56。
> 图（相对 `pentax/`）：放大 `_analysis/refs/m59_hires_top3.png`、`m59_hires_cluster21_24.png`、`m59_hires_14_15.png`、`m59_hires_ev11.png`、`m59_crop_top3.png`、`m59_crop_rightcluster.png`、`m59_crop_cluster_top21.png`、`m59_crop_left_14_15.png`、`m59_crop_ev11.png`；现状 4× `m59_cur_topleft.png`、`m59_cur_cluster.png`、`m59_cur_ev.png`；**原型** `m59_status_proto.png`（sha256 EFCA48…77FA；+ `m59_proto_topleft.png`、`m59_proto_cluster2.png`、`m59_proto_ev.png`）。

## 0. 结论
1. **三图标都画得出来，建议补全**：#3 顶栏「圆角竖片+方框+斜笔」、#21 右簇上「盾形徽章+内框」、#24 右簇右「照片+色轮」。原型 480×320 1:1 目视可辨，`ImageChops` diff 只落 5 个改动区、区外 0 px。
2. **#11**：删 12px `±` 文本，换 ≈16×16 对角 +/− 方框（照手册形状）；**不加数值**（手册此位无值，+1.0 是 #19 闪光曝光补偿）。
3. **#14/#23 不换位**：编号引线与图内可见文字本身互斥（§3.2）；只改 docstring 的「对调」措辞。
4. **建议 `STATUS_LIST_ONLY = ()`（0 项，26/26）**；若审查坚持 #3 语义不认，才回退为只留 #3（1 项，25/26，且那时不画 #3）。
5. 现有测试**无渲染像素/sha 断言** → 只 `test_status_drawn_field_coverage_is_honest` 必改；`docs/images/k3ii-realscreen-status.png`、`-select.png`（select 以 status 调暗为底）、`-four.png` 需重生成并同步 sha。

## 1. 现状量测（480×320；PIL textbbox / 像素扫描实测）
- 顶栏：`P` ink x8–28；USER1/HYPER 右缘 x72；星标 79–93×11–25；**x 94–347 全空**；WiFi 起 x348；EV/ISO 框顶 y36。→ #3 可放 x104–130、y7–25。
- EV 框 (246,36,470,96)：现 `±` ink (252,44)–(259,51)；tick 从 x274 起、最高 y50（中央长 tick）；标签 y66 起。→ 左上 x250–266/y39–55 空。
- 右簇：旧空矩形 (344,168)–(376,178)（EDGE，32×10）；SPOT ink (338,180)–(382,192)，anchor (360,186) px16；AWB ink 283–316×211–221；闪电 350–372×224–256；卡图标 (394,286)–(414,302)、`2000` (422,304)–(470,320)。
- 右簇右侧 x401–470、y163–285 全空（BG）→ #24。SPOT 上沿离 ISO 框底(162)仅 18px；要画 22px 高徽章须把 SPOT 下移。

## 2. 三图标方案（坐标沿用 render_status 现有像素坐标；颜色常量 TEXT(240)/DIM(170)/BG(15)/PANEL(26)）
### 2.1 #3 顶栏第三图标（手册：左圆角竖片 + 方框 + 左下→右上粗斜笔/箭头；约 26×18）
> 只能确认剪影（m55 称「叠帧图标」）；语义「Digital Filter/HDR/Pixel Shift」三功能共用一槽，**无法确认斜笔/叠帧的确切含义**，按剪影近似、不宣称语义。
```python
# 星标(79..93) 与 WiFi(348..) 之间；旧 0 non-BG → 原型 156
d.rounded_rectangle((104, 7, 114, 25), radius=3, outline=DIM, width=1)  # 左圆角竖片
d.rectangle((113, 8, 130, 23), outline=TEXT, width=1)                   # 方框
d.line((116, 21, 127, 11), fill=TEXT, width=2)                            # 斜笔
d.polygon([(114, 22), (121, 20), (118, 15)], fill=TEXT)                  # 笔尖
```
至少 `方框+斜线` 就够可辨；左竖片是剪影 distinctive 部分。左右上下都留 ≥10px，不碰任何文字。

### 2.2 #21 Drive Mode（右簇上）
手册：横卧盾形/透镜形徽章轮廓 + 内嵌横幅小方框。原型包围盒 x341–379×y163–184。
```python
# 原 _text(d,(360,186),"SPOT",16,TEXT,anchor="mm") → anchor y=192（ink 186..197，与徽章间留 1 行）
# 原 d.rectangle((344,168,376,178), outline=EDGE) 删除（先清该区）
d.line([(360,163),(379,168),(375,181),(360,184),(345,181),(341,168),(360,163)],
       fill=DIM, width=1, joint="curve")
d.rectangle((351, 168, 369, 178), outline=TEXT, width=1)
```
不换 SPOT 也能塞 32×10 无徽章内框（可辨性弱）——**建议换 SPOT 到 (360,192)**（无测试断言坐标；SPOT 与 AWB/闪电仍不挤）。实测：徽章顶条区 (345,163)–(377,168) non-BG 0→32；徽章底 184 与 SPOT ink 186 间空 1 行；ISO 框底 162→徽章顶 163 贴 1px。

### 2.3 #24 Custom Image（右簇右）
手册：白底照片框（左上圆/镜头，内部小图形）+ 右下叠 8 辐色轮。包围盒约 402–446×188–223。
```python
d.rounded_rectangle((402, 188, 436, 214), radius=2, fill=TEXT)       # 照片白框
d.ellipse((407, 193, 420, 206), fill=BG); d.ellipse((411, 197, 416, 202), fill=TEXT)  # 镜头
d.polygon([(402, 212), (412, 203), (422, 212)], fill=BG)              # 山形（可省）
cx, cy, r = 437, 214, 9
d.ellipse((cx-r, cy-r, cx+r, cy+r), fill=BG, outline=TEXT, width=1)   # 色轮
for ang in (0, 45, 90, 135):
    a = math.radians(ang); dx, dy = r*math.cos(a), r*math.sin(a)
    d.line((cx-dx, cy-dy, cx+dx, cy+dy), fill=TEXT, width=1)
d.ellipse((cx-2, cy-2, cx+2, cy+2), fill=BG)                            # 轮心
```
（`math` 可模块级 import，或仿 `_dial` 局部 import。）non-BG 0→746；与 SPOT(≤382)、闪电(≤372×224–256)、卡图标(y≥286) 都不冲。

## 3. #11 与 #14/#23
### 3.1 #11 EV Compensation/Exposure Bracketing（建议改）
手册 p.12：EV 框左上是一个 ≈16×16 对角分割方框（左上 +、右下 −），不是裸 `±`。**此位画面无 EV 数值**；+1.0 是 #19（别把数值搬来「加强」）。
```python
# 删 _text(d,(252,40),"±",12,DIM)；原型替换为：
d.rectangle((249, 38, 271, 56), fill=PANEL)        # 清旧 ±；盒底 PANEL，同色不动边框
d.rectangle((250, 39, 266, 55), outline=TEXT, width=1)
d.line((250, 55, 266, 39), fill=DIM, width=1)       # 对角
d.line((253, 44, 259, 44), fill=TEXT, width=1); d.line((256, 41, 256, 47), fill=TEXT, width=1)
d.line((259, 51, 265, 51), fill=TEXT, width=1)
```
不碰 tick（x274）与边框；仅改 EV 框左上 16×16 区。建议 docstring/README 的「±」→「± 方框」。
### 3.2 #14/#23 位置（建议不换）
- 现状：#14 语义（SPOT=AE Metering）在中央 (360,186)；#23 语义（左框 54–84×188–214 的方框+点 AF 靶框）。
- 编号图：引线 #14 落左框（图内是圆靶/测光样图标）、#15 落 AF.S、#23 落中央框——但**中央框里明明白白写着 SPOT**（AE Metering 示例值）。即手册「编号引线」与「图内可见文字」互相矛盾；严格按编号换位会把 SPOT 搬到左框，反而离 p.12 页图可见内容更远。
- 结论：**不换位**；保持「SPOT 居中（按可见内容=AE Metering）、AF 靶框在左」。只把 `realscreen.py:18-20,131` 的「#14 与 #23 位置相对编号图对调」改成：「编号引线 #14 在左框、#23 在中央（图内却写 SPOT）；本实现按可见内容归属，不换位」。换位要改布局/diff/截屏 sha/文档，无测试收益，不值。

## 4. STATUS_LIST_ONLY 与测试
- **推荐最终 `STATUS_LIST_ONLY = ()`**（0 项；26/26 有近似呈现）。备选：审查若只否 #3 → `(STATUS_ITEMS[2],)`（25/26，且那时不画 #3）。**一旦 #21/#24 按 §2 画了，就不该再留 list-only**。
- 改 `tests/test_ui_realscreen.py:260-277`：旧 3/23 断言全部作废：`len(...)==...==3` → `assert STATUS_LIST_ONLY == ()`；`set(...) < set(STATUS_ITEMS)` 对空集为 False，改 `<=` 或删；`len(drawn)==23` → `==26`；三个 `for only in (...): assert only in STATUS_LIST_ONLY` → 断言三者 in drawn / not in STATUS_LIST_ONLY；保留 AE Lock、Operation guide、Flash Exposure Compensation、SR 的 in drawn 断言。
- **加画面级 pixel guard**（m55 批评「只测常量」；一删图元就绿）。阈值来自原型实测：
```python
from k3ii.ui.realscreen import render_status, BG, TEXT
im = render_status()
def nonbg(box):
    return sum(c for c, col in im.crop(box).getcolors(1 << 20) if col != BG)
assert nonbg((102, 5, 132, 27)) >= 80      # #3  (原型 156；旧 0)
assert nonbg((345, 163, 377, 168)) >= 20   # #21 徽章顶条 (32；旧空矩形上方 0)
assert nonbg((400, 186, 451, 226)) >= 300  # #24 (746；旧 0)
assert im.getpixel((250, 39)) == TEXT      # #11 方框上沿 (旧 PANEL)
```
（用 `.getcolors` 而非 `.getdata()` 避开 Pillow deprecation warning；同改测试 docstring「26 项 26/26；#14/#23 按可见内容、不换位」。）
- 其他测试无影响（grep `tests/` 无 `render_status|realscreen-status|cb26651370cb` 断言）；pixel guard 并入原 test 则 518 不变，另起新 test 则 519。
- 需同步文档/图：`realscreen.py` docstring 15–20、126–136、188–195 与行 218/242/247 附近；`README.md:317`；`docs/PENTAX-K3II-当前入口-2026-12-17.md:65` 等 `STATUS_LIST_ONLY` 提及处（grep 约 20 处，含 m53/m56 历史报告可只加更正注）。`_analysis/m54_refresh_realscreen_previews.py` 重生成 4 图+合图 → 新 sha（status/select/four 变，不能预先写死）。

## 5. 完成判据 与 未确认边界
**完成判据（全部满足才收）**
1. 像素：`render_status()` 480×320 1:1 目视——顶栏第 3 个图形、右簇上徽章、右簇右照片+色轮清楚可辨；SPOT 仍完整可读、无重叠（徽章/文字间 ≥1 空行）；#11 方框及 +/− 可辨。
2. diff 守卫（一次性脚本）：与旧 `docs/images/k3ii-realscreen-status.png` (sha cb26651370cb) 的差 ≤ 5 区 `(102,5,132,27)`、`(247,36,269,57)`、`(338,162,385,185)`、`(400,186,451,226)`、`(330,179,392,199)`，区外 0 px（原型实测 0）。
3. 断言：改后的 `test_status_drawn_field_coverage_is_honest` 绿（`STATUS_LIST_ONLY==()`、drawn==26、4 条 pixel guard 过）；`pytest tests/test_ui_realscreen.py -q -o addopts=` 全绿（13 或 14 项）。
4. 图/文档：`docs/images/k3ii-realscreen-{status,select,four}.png` 重生成（select/four 随之变），新 sha 记入报告/README；README、入口、docstring 的 23/26→26/26、`STATUS_LIST_ONLY` 3→0 一致；m54 脚本预览目视。

**未确认边界**
- #3：只能按剪影画；它可能是「叠帧/滤镜笔」，确切语义无法从 30–40px 扫描确认，docstring 须写「近似剪影」。
- #21：徽章简化为 6 顶点 + 内框；#24：细节为近似（镜头/山形/8 辐轮意译），非逐像素；#11 方框大小/位置同样为读图近似。
- 手册 #14/#23 的编号引线为何与图内 SPOT 矛盾（是否误印）无法确认 → 不换位。
- 未动：m55 提到 EV 框左侧第 4 个 e-dial 弧仍缺（#8 只画 3 处）；`wb_fine="WB G1 A1"` 等历史近似照旧。未跑 pytest 全量（只读任务）；未改代码，原型仅 `_analysis/refs` 临时图。

## 6. 附注：写报告期间工作树出现并发的 m59 改动（非本调研所改，18:5x 读到）
- `k3ii/ui/realscreen.py` / `tests/test_ui_realscreen.py` 已被他人改（`_filter_pad/_drive_icon/_custom_image_icon/_evcomp_icon`、`STATUS_LIST_ONLY=()`、新增 `test_status_icons_are_actually_drawn`、`_drive_icon` y154–168 等）。**本报告 §1–§5 的坐标/量测/阈值以 HEAD 92c0470 为基线，不适用于那套新坐标**；其实现另见实施报告。
- 风险点（仅从当前 diff/渲染看）：`_drive_icon` 画在 y154–168，覆盖 ISO 框底边 y162（x348–372），且 `_filter_pad` 自 x95 起贴星标(93)。若沿用该实现，请按实图复核「不破坏布局」；本设计是把 #21 放 163–184、SPOT 下移 192（§2.2）。其新 pixel guard 只查 `>=12` non-bg，仍分不清旧空矩形与徽章（可用 §4 的 `(345,163)–(377,168) ≥ 20` 补强）。
