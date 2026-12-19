# -*- coding: utf-8 -*-
"""v35.0 Phase C2：工作区安全面板排布（panel_layout 纯几何 + TkApp.arrange_panels 接线，不建 Tk）。"""

import pytest

from k3ii.ui import panel_layout as PL
from k3ii.ui.viewport import clamp_point
from k3ii.ui.window_layout import WindowLayout

ITEMS = [('float', 515, 440), ('body', 790, 312), ('controls', 587, 658)]
SIZES = {wid: (w, h) for wid, w, h in ITEMS}


def _overlap_any(pos, sizes):
    keys = list(pos)
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = keys[i], keys[j]
            if PL.rect_overlap((pos[a][0], pos[a][1]) + sizes[a], (pos[b][0], pos[b][1]) + sizes[b]):
                return True
    return False


def test_pack_region_layouts_and_rejections():
    one = PL.pack_region([('float', 515, 440)], 600, 500, gap=3)
    assert one == ({'float': (0, 0)}, (515, 440))
    assert PL.pack_region([('float', 515, 440)], 514, 500, gap=3) is None
    two = PL.pack_region(ITEMS[:2], 1310, 500, gap=3)
    assert two is not None and two[1][0] <= 1310 and two[1][1] <= 500
    assert not _overlap_any(two[0], SIZES)
    stacked = PL.pack_region(ITEMS[:2], 800, 800, gap=3)
    assert stacked is not None and not _overlap_any(stacked[0], SIZES)
    three = PL.pack_region(ITEMS, 1215, 1384, gap=3)
    assert three is not None
    rel, (uw, uh) = three
    assert (uw, uh) == (1105, 973), 'float+controls 一行 1105×658 + body 在下 → 1105×973（面积最小）'
    assert rel['float'] == (0, 0) and rel['controls'] == (518, 0) and rel['body'] == (0, 661)
    assert not _overlap_any(rel, SIZES)
    assert PL.pack_region(ITEMS, 1104, 973, gap=3) is None, '差 1px 放不下就该失败而不是硬塞'
    assert PL.pack_region(ITEMS, 1105, 973, gap=3) is not None
    assert PL.pack_region(ITEMS + [('extra', 100, 100)], 3000, 3000, gap=3) is None
    assert PL.pack_region([], 100, 100, 3) is None
    assert PL.pack_region(ITEMS, 0, 100, 3) is None
    assert PL.pack_region(ITEMS, 100, 100, 3) is None
    assert PL.pack_region(ITEMS[:1], 100, 100, gap=-1) is None


def test_plan_panel_positions_real_workarea_tile_right():
    work = (0, 0, 2560, 1392)
    # M3：Tk winfo_rootx/y/width/height 给的是**客户区**（真实 CUA 反推 main client anchor=(16,39,1034,1293)）。
    anchor = (16, 39, 1034, 1293)
    pos, mode = PL.plan_panel_positions(anchor, ITEMS, work, gap=3, margin=2)
    assert mode == 'tile_right', mode
    assert set(pos) == {'float', 'body', 'controls'}
    assert pos == {'float': (1053, 39), 'controls': (1571, 39), 'body': (1053, 700)}, pos
    for wid, (x, y) in pos.items():
        w, h = SIZES[wid]
        assert x >= 2 and y >= 2 and x + w <= 2560 - 2 and y + h <= 1392 - 2, (wid, pos[wid])
        assert not PL.rect_overlap((x, y, w, h), anchor), (wid, pos[wid])
    assert not _overlap_any(pos, SIZES)
    assert pos['float'][1] == pos['controls'][1] and pos['body'][1] > pos['float'][1], 'float+controls 同行，body 在下方'
    # 旧单列在 1392 工作区放不下（1416>1388），因此不是 legacy；调用方负责选 plan。
    assert not PL.legacy_positions_valid({'float': (1343, 10), 'body': (1343, 458), 'controls': (1343, 778)},
                                         ITEMS, anchor, work)


def test_plan_panel_positions_left_and_offset_workarea():
    work = (100, 50, 2560, 1392)
    anchor = (1400, 80, 1034, 1293)   # 左侧有空间；右侧不够 2 列
    pos, mode = PL.plan_panel_positions(anchor, ITEMS, work, gap=3, margin=2)
    assert mode in ('tile_left', 'tile_right'), mode
    for wid, (x, y) in pos.items():
        w, h = SIZES[wid]
        assert x >= work[0] + 2 and y >= work[1] + 2 and x + w <= work[0] + work[2] - 2 and y + h <= work[1] + work[3] - 2
        assert not PL.rect_overlap((x, y, w, h), anchor)
    assert not _overlap_any(pos, SIZES)


def test_plan_panel_positions_tile_work_and_small_cascade():
    # 左右侧都放不下，但整个工作区能打包：允许覆盖主窗（tile_work），面板彼此不叠且全在工作区内。
    work = (0, 0, 1400, 1000)
    anchor = (100, 100, 1034, 800)
    pos, mode = PL.plan_panel_positions(anchor, ITEMS, work, gap=3, margin=2)
    assert mode == 'tile_work', mode
    assert not _overlap_any(pos, SIZES)
    for wid, (x, y) in pos.items():
        w, h = SIZES[wid]
        assert x >= 2 and y >= 2 and x + w <= 1398 and y + h <= 998
    # 1366×728：四窗面积不足，连整屏 3 面板都放不下 → cascade_work，每个点仍 clamp 在工作区内。
    work = (0, 0, 1366, 728)
    anchor = (166, 39, 1034, 672)   # compact 客户区（CUA 外框 x165+1/client y39）
    pos, mode = PL.plan_panel_positions(anchor, ITEMS, work, gap=3, margin=2)
    assert mode == 'cascade_work', mode
    for wid, (x, y) in pos.items():
        w, h = SIZES[wid]
        assert x >= 2 and y >= 2 and x + w <= 1366 - 2 and y + h <= 728 - 2, (wid, pos[wid])
    assert PL.plan_panel_positions(anchor, [], work) == ({}, 'empty')
    # 极小工作区也返回合法工作区内位置（贴留白/收缩）。
    pos2, mode2 = PL.plan_panel_positions((0, 0, 800, 600), [('controls', 587, 658)], (0, 0, 800, 600), gap=3, margin=2)
    assert mode2 == 'cascade_work' and pos2['controls'] == (2, 0), '高 658 > 工作区 600 → y 贴工作区顶 0；x=2 在界内'


def test_plan_panel_positions_anchor_outside_workarea_never_leaks():
    """reviewer M1：anchor 在 work 外/部分越界（多显示器、拖出屏）时结果仍全在工作区内，不选坏侧边。"""
    cases = [
        ((1600, 100, 1034, 1293), (0, 0, 1366, 728), 'cascade_work'),   # 完全在 work 右侧；三窗工作区放不下→cascade
        ((4000, 100, 1034, 1293), (0, 0, 2560, 1392), 'tile_work'),    # 远右；整屏打包（允许盖主窗，面板互不叠）
        ((-4000, 100, 1034, 1293), (0, 0, 2560, 1392), 'tile_work'),  # 远左
        ((1200, 100, 1034, 1293), (0, 0, 1366, 728), 'cascade_work'),  # 部分越右：侧边求交后不可用，禁把面板甩出右缘
        ((-500, 100, 1034, 1293), (0, 0, 1366, 728), 'cascade_work'), # 部分越左
    ]
    for anchor, work, want_mode in cases:
        pos, mode = PL.plan_panel_positions(anchor, ITEMS, work, gap=3, margin=2)
        assert mode == want_mode, (anchor, mode)
        for wid, (x, y) in pos.items():
            w, h = SIZES[wid]
            assert x >= work[0] + 2 and y >= work[1] + 2, (anchor, wid, pos[wid])
            assert x + w <= work[0] + work[2] - 2 and y + h <= work[1] + work[3] - 2, (anchor, wid, pos[wid], work)
        if mode != 'cascade_work':
            assert not _overlap_any(pos, SIZES), (anchor, mode)
    # 偏移工作区 + anchor 在 work 外：同样不越界。
    work = (100, 50, 2560, 1392)
    pos, mode = PL.plan_panel_positions((4000, 100, 1034, 1293), ITEMS, work, gap=3, margin=2)
    assert mode == 'tile_work'
    for wid, (x, y) in pos.items():
        w, h = SIZES[wid]
        assert x >= 102 and y >= 52 and x + w <= 2658 and y + h <= 1440
    # 负 gap / 重复 id 显式拒绝，不产出坏几何。
    with pytest.raises(ValueError):
        PL.plan_panel_positions((16, 39, 1034, 1293), ITEMS, (0, 0, 2560, 1392), gap=-1, margin=2)
    with pytest.raises(ValueError):
        PL.plan_panel_positions((16, 39, 1034, 1293), ITEMS, (0, 0, 2560, 1392), gap=3, margin=-1)
    with pytest.raises(ValueError):
        PL.plan_panel_positions((16, 39, 1034, 1293), [('float', 515, 440), ('float', 100, 100)], (0, 0, 2560, 1392))


def test_legacy_positions_valid_and_overlap_helpers():
    work = (0, 0, 2560, 1440)
    anchor = (293, 234, 800, 1199)
    good = {'float': (1105, 148), 'body': (1105, 530), 'controls': (1105, 800)}
    # 使用与旧 arrange 输出一致的高度（刻意给足间隔）验证合法。
    items = [('float', 480, 370), ('body', 640, 250), ('controls', 520, 640)]
    assert PL.legacy_positions_valid(good, items, anchor, work)
    # anchor 必须在 work 内（M3/小项：外框越界/负尺寸不合法）；位置/尺寸必须是正整数坐标。
    assert not PL.legacy_positions_valid(good, items, (2500, 234, 800, 1199), work), 'anchor 越出 work → 不合法'
    assert not PL.legacy_positions_valid(good, items, (-10, 234, 800, 1199), work)
    assert PL.legacy_positions_valid(good, items, anchor, work), '前提保持不变'
    assert not PL.legacy_positions_valid({**good, 'float': (1105.0, 148)}, items, anchor, work), '非整数坐标不合法'
    assert not PL.legacy_positions_valid(good, [('float', 0, 370), ('body', 640, 250), ('controls', 520, 640)], anchor, work)
    assert not PL.legacy_positions_valid(good, [('float', 480, 370), ('body', 640, 250), ('controls', 520, 640)] + [('body', 1, 1)], anchor, work), '重复 id 不合法'
    assert not PL.legacy_positions_valid(good, items, (1105, 148, 800, 300), work), '压主窗 → 不合法'
    bad_oob = dict(good); bad_oob['controls'] = (1105, 850)
    assert not PL.legacy_positions_valid(bad_oob, items, anchor, work), '越出工作区 → 不合法'
    overlap = {'float': (1105, 148), 'body': (1105, 160), 'controls': (1105, 800)}
    assert not PL.legacy_positions_valid(overlap, items, anchor, work), '面板互叠 → 不合法'
    # 偏移工作区。
    work2 = (100, 50, 2560, 1440)
    anchor2 = (393, 284, 800, 1199)
    good2 = {k: (x + 100, y + 50) for k, (x, y) in good.items()}
    assert PL.legacy_positions_valid(good2, items, anchor2, work2)
    assert PL.rect_overlap((0, 0, 10, 10), (10, 0, 10, 10)) is False
    assert PL.rect_overlap((0, 0, 11, 10), (10, 0, 10, 10)) is True


class _FRoot:
    def __init__(self, x=8, y=8, w=1036, h=1325, sw=2560, sh=1440, work=None):
        self.rect = (x, y, w, h); self.screen = (sw, sh); self.work = work
        if work is not None:
            self.work_area_override = work
    def update_idletasks(self): pass
    def winfo_rootx(self): return self.rect[0]
    def winfo_rooty(self): return self.rect[1]
    def winfo_width(self): return self.rect[2]
    def winfo_height(self): return self.rect[3]
    def winfo_screenwidth(self): return self.screen[0]
    def winfo_screenheight(self): return self.screen[1]


class _FPanel:
    def __init__(self, size):
        self.size = size; self.pos = None
    def size_hint(self): return self.size
    def move(self, x, y): self.pos = (int(x), int(y))
    def show(self): pass
    def hide(self): pass
    def update_frame(self, *a): pass
    def update_state(self, *a, **k): pass


def _fake_app(work=None, anchor_rect=(16, 39, 1034, 1293), panel_sizes=None):
    from k3ii.ui.app import TkApp
    app = TkApp.__new__(TkApp)
    app._responsive = True   # v35 C2 仅响应式启用 workarea/外框扩展
    app.root = _FRoot(*anchor_rect, work=work)
    app.window_layout = WindowLayout()
    app._panels = {k: _FPanel(v) for k, v in (panel_sizes or {}).items()}
    app._statuses = []
    app._set_status = lambda text, sticky=0.0: app._statuses.append(text)
    for k in app._panels:
        app.window_layout.open(k)
    return app


def test_app_arrange_panels_uses_workarea_and_tile_then_cascade():
    # 实际工作区 2560×1392：客户区 anchor(16,39,1034,1293) 先扩成保守外框 (8,7,1050,1333)；
    # 旧单列 1416/1426 放不下 → tile_right，全部在工作区内、不压外框。
    app = _fake_app(work=(0, 0, 2560, 1392), panel_sizes=SIZES)
    pos = app.arrange_panels()
    assert app._panel_layout_mode == 'tile_right', app._panel_layout_mode
    assert set(pos) == set(SIZES)
    assert pos == {'float': (1061, 7), 'controls': (1579, 7), 'body': (1061, 668)}, pos
    for wid, (x, y) in pos.items():
        w, h = SIZES[wid]
        assert x >= 2 and y >= 2 and x + w <= 2558 and y + h <= 1390
        assert not PL.rect_overlap((x, y, w, h), (8, 7, 1050, 1333)), '不压扩出的主窗外框'
        assert app._panels[wid].pos == (x, y)
    assert not _overlap_any(pos, SIZES)
    assert any('小屏安全降级' in s for s in app._statuses), app._statuses
    # 小屏 1366×728：cascade_work，每窗仍完全在工作区内（可能覆盖主窗，面积不足的诚实降级）。
    app2 = _fake_app(work=(0, 0, 1366, 728), anchor_rect=(166, 39, 1034, 672), panel_sizes=SIZES)
    pos2 = app2.arrange_panels()
    assert app2._panel_layout_mode == 'cascade_work', app2._panel_layout_mode
    for wid, (x, y) in pos2.items():
        w, h = SIZES[wid]
        assert x >= 2 and y >= 2 and x + w <= 1364 and y + h <= 726, (wid, pos2[wid])
        assert app2._panels[wid].pos == (x, y)
    assert any('极小屏逐窗贴边' in s for s in app2._statuses), app2._statuses
    # 旧 100% 2560×1440 全屏（无任务栏）：单列仍合法 → legacy，旧几何/状态不提示降级。
    app3 = _fake_app(work=(0, 0, 2560, 1440), anchor_rect=(16, 39, 1034, 1293), panel_sizes=SIZES)
    pos3 = app3.arrange_panels()
    assert app3._panel_layout_mode == 'legacy', app3._panel_layout_mode
    assert not any('小屏安全降级' in s for s in app3._statuses)


def test_open_panel_restores_saved_position_clamped_into_workarea():
    from k3ii.ui.app import TkApp
    from k3ii.ui.window_layout import WindowLayout
    app = TkApp.__new__(TkApp)
    app._responsive = True
    app.root = _FRoot(166, 39, 1034, 672, sw=1366, sh=728, work=(0, 0, 1366, 728))
    app.window_layout = WindowLayout()
    p = _FPanel((515, 440))
    app._panels = {'float': p}
    app._ensure_panel = lambda key: app._panels[key]
    app._window_positions = {'float': [-500, 999]}   # 上次记住但当前屏外
    app.auto_arrange = False; app._restoring_prefs = False; app.ui_prefs_path = None
    app._statuses = []; app._set_status = lambda text, sticky=0.0: app._statuses.append(text)
    app._save_ui_prefs = lambda: True
    app._refresh_controls_panel = lambda: None
    app._last_capture = None; app._last_state = {}; app._shot_count = 0; app._shot_until = 0.0
    assert app.open_panel('float') is True
    assert p.pos == clamp_point(-500, 999, 515, 440, (0, 0, 1366, 728), margin=4) == (4, 284)
    # 非响应式（旧模式）：不 clamp，保存位置原样应用。
    class _BareRoot: pass
    p2 = _FPanel((515, 440))
    app2 = _app_bare(_BareRoot(), p2, (-500, 999))
    assert app2.open_panel('float') is True and p2.pos == (-500, 999), '旧模式零影响：无 _responsive 不 clamp'


def _app_bare(root, panel, saved):
    from k3ii.ui.app import TkApp
    app = TkApp.__new__(TkApp)
    app.root = root; app.window_layout = WindowLayout(); app._panels = {'float': panel}
    app._ensure_panel = lambda key: app._panels[key]
    app._window_positions = {'float': list(saved)}; app.auto_arrange = False
    app._restoring_prefs = False; app.ui_prefs_path = None; app._last_capture = None
    app._last_state = {}; app._shot_count = 0; app._shot_until = 0.0
    app._statuses = []; app._set_status = lambda text, sticky=0.0: app._statuses.append(text)
    app._save_ui_prefs = lambda: True; app._refresh_controls_panel = lambda: None
    return app
