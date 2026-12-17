# m65：M1 修复 — Movies Detailed 取消 selection 浮层后 caption 错回 Still（2026-12-18 03:14–03:18 本机）

> 触发：独立审计 12-18 §4.1 M1；[对照复核](../docs/PENTAX-K3II-独立审计报告-对照复核-2026-12-18.md) §2.1 接受。计划：[自主长程计划 v20.0](../docs/PENTAX-K3II-自主长程计划-v20.0-2026-12-18.md) A1。
> 时点：T0 03:14:10；修复+测试+fast 完成 03:17:39–03:18 本机。

## 1. 修复前（c6e5e58 / 3e6fb9d / daa03d1 同代码 36878c2）

- 序列：`PLAY → KEY8F → 4WR → 4WOK → KEY91 → KEY8F → KEY8F`（Movies Detailed → 开浮层 → DISP 取消）。
- 末态实测（03:15 左右）：`page=pb_detail`，`_pb_detail_kind='movie'`，`info.detail_kind='movie'`，`fields_drawn=28`，`fields_on_page=28`；但 `caption == CAPTION_PB_DETAIL`（Still 版，含“Still p1+Page2 共 46 项”）为 True，`caption == CAPTION_PB_DETAIL_MOVIE` 为 False。
- BFS（含 caption 的 8 元组状态，11 键 × 5460）：`pb_detail+movie` 120 个状态，其中 **60** 个 caption 错；其余页面 caption 一致。
- 根因：`k3ii/ui/realscreen.py:1271-1279` 的 KEY8F 取消分支原写 `self.caption = self.CAPTIONS[self.page]`；`CAPTIONS['pb_detail']` 固定为 Still。`_render` 却按 `_pb_detail_kind=='movie'` 画 Movies → 画面 Movies + caption Still。

## 2. 修复（`k3ii/ui/realscreen.py`，m65）

1. KEY8F 取消/开浮层统一处：`page == 'pb_detail' and _pb_detail_kind == 'movie'` → `self.caption = CAPTION_PB_DETAIL_MOVIE`，否则 `CAPTIONS[self.page]`（`realscreen.py:1278-1285`）。
2. 状态残留清理：4WOK 确认到非 Detailed 模式时 `_pb_detail_kind = 'still'`（1294-1296）；PLAY 退出 Playback 时 `_pb_detail_kind = 'still'`（1339）。
3. 未改 `_render` 的 kind 逻辑；未改 KEY91 的切换分支（1301-1306，原已正确）。

## 3. 测试（`tests/test_ui_realscreen.py`，+2 → 全量 530→532）

- `test_detailed_movie_overlay_cancel_restores_movie_caption`（:676）：精确序列后断言 `caption == CAPTION_PB_DETAIL_MOVIE` 且 `!= CAPTION_PB_DETAIL`，`detail_kind=movie`、`fields_drawn=28`；PLAY 退出/再进后 `_pb_detail_kind == 'still'`。
- `test_playback_caption_matches_state_for_all_reachable_states`（:693）：11 键 BFS 全可达状态；每状态按 (page, detail_kind) 算期望 caption，`bad == []`；`len(seen) >= 3000` 防漏枚举。
  - 修复后实测：**3720** 状态（清理 `_pb_detail_kind` 残留使 5460→3720，预期合并）、movie-detail **60**、caption mismatch **0**。修复前分别是 5460 / 120 / 60。
- 聚焦：`tests/test_ui_realscreen.py` → **27 passed in 2.33 s**（+2）。

## 4. 修复后实测（03:17–03:18 本机）

```text
after cancel: page pb_detail kind movie info_kind movie fields 28 caption_is_movie True caption_is_still False
after PLAY exit kind still; PLAY enter kind still
BFS after: states 3720, movie_detail 60, bad 0
pytest --collect-only → 532 tests collected
sandbox_gate.py --fast → exit 0, 41.4 s (verify_all 25.7 / verify_lv 14.3 / consistency 1.4; pytest SKIP)
consistency_check → 全部一致（入口/README 530→532：README line9 与 line36、当前入口 line16 与 line90；其余历史 530 保留）
m41_doc_audit → 162/162/0（未新增未解释）
```

## 5. 变更文件 / 提交

- `k3ii/ui/realscreen.py`（10 行改动）、`tests/test_ui_realscreen.py`（+59 行）、`README.md` 与 `docs/PENTAX-K3II-当前入口-2026-12-17.md`（仅测试数 530→532 及历史轨迹）；提交见 git log（消息含 m65）。
- 未改：镜像、基线、`DETAILED_ITEMS`、`STATUS_*`、其他渲染。

## 6. 未完成/后续

- 全量 532 门禁待 A3 收尾后跑；`verify_evening`/selfcheck/demo 未重跑（改动仅在 UI 状态机）。
- A2 审计文档更正（含 C14/C19 改“部分成立”、BFS 5460→详见本条）待做。
