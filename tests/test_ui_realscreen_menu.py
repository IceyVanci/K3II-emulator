# -*- coding: utf-8 -*-
"""v35.0 Phase B（Menu P2）：realscreen 宿主演示菜单渲染/页签/只读子页/Playback/帮助回归。"""

from PIL import Image
import pytest

from k3ii.ui.hostmenu import (CATEGORIES, DETAIL_LAYER, MENU_TABS, MENU_TAB_ORDER, NOTICE_ENTER_OTHER,
                              NOTICE_RAW_ONLY, NOTICE_READ_ONLY_CHILD, NOTICE_READ_ONLY_MOVE,
                              ROOT_LAYER, SUBMENU_LAYER, HostMenuModel, root_values, submenu_values, tab_values)
from k3ii.ui.hostparams import HostParams
from k3ii.ui.realscreen import (CAPTION, CAPTION_LIVEVIEW, CAPTION_MENU, CAPTION_PANEL_C, CAPTION_PB_DETAIL,
                                CAPTION_PB_DETAIL_MOVIE, CAPTION_PB_SELECT, CAPTION_PB_STD, CAPTION_SELECT,
                                REALSCREEN_KEY_LEGEND, RealStatusSource, render_menu, _menu_window)
import k3ii.ui.realscreen as Rmod

FIRST_ITEM = {
    'A1': 'exposure_mode', 'A2': 'lens_correction', 'A3': 'live_view', 'A4': 'instant_review',
    'B1': 'slideshow', 'C1': 'movie_exposure_setting', 'D1': 'language_w', 'D2': 'usb_connection',
    'D3': 'flicker_reduction', 'D4': 'pixel_mapping', 'E1': 'ev_steps', 'E2': 'bracketing_order',
    'E3': 'afs_setting', 'E4': 'save_rotation_info',
}
ROW_COUNT = {'A1': 7, 'A2': 7, 'A3': 6, 'A4': 6, 'B1': 6, 'C1': 7, 'D1': 7, 'D2': 7,
             'D3': 5, 'D4': 6, 'E1': 7, 'E2': 7, 'E3': 7, 'E4': 6}
TAB_META = {
    'A1': ('Rec. Mode 1', 'rec', 'Rec. Mode', 1, 4),
    'A2': ('Rec. Mode 2', 'rec', 'Rec. Mode', 2, 4),
    'A3': ('Rec. Mode 3', 'rec', 'Rec. Mode', 3, 4),
    'A4': ('Rec. Mode 4', 'rec', 'Rec. Mode', 4, 4),
    'B1': ('Playback 1', 'playback', 'Playback', 1, 1),
    'C1': ('Movie 1', 'movie', 'Movie', 1, 1),
    'D1': ('Set-up 1', 'setup', 'Set-up', 1, 4),
    'D2': ('Set-up 2', 'setup', 'Set-up', 2, 4),
    'D3': ('Set-up 3', 'setup', 'Set-up', 3, 4),
    'D4': ('Set-up 4', 'setup', 'Set-up', 4, 4),
    'E1': ('Custom Setting 1', 'custom', 'Custom Setting', 1, 4),
    'E2': ('Custom Setting 2', 'custom', 'Custom Setting', 2, 4),
    'E3': ('Custom Setting 3', 'custom', 'Custom Setting', 3, 4),
    'E4': ('Custom Setting 4', 'custom', 'Custom Setting', 4, 4),
}


def test_render_menu_root_all_tabs_pixels_modulo_and_validation():
    base = render_menu()
    assert base.size == (480, 320) and base.mode == 'RGB' and base.getbbox() is not None
    raw0 = base.tobytes()
    assert render_menu(root_selected=1).tobytes() != raw0
    assert render_menu(root_values={'card': '2'}).tobytes() != raw0
    assert render_menu(notice=NOTICE_ENTER_OTHER).tobytes() != raw0
    # 7 项取模：8 → 1（card 选中）；6 → pixel_shift。
    assert render_menu(root_selected=8).tobytes() == render_menu(root_selected=1).tobytes()
    assert render_menu(root_selected=-1).tobytes() == render_menu(root_selected=6).tobytes()
    # 14 个页签画面都可渲染且互不相同（与默认 A1 不同）。
    pixels = {}
    for code in MENU_TAB_ORDER:
        im = render_menu(tab_code=code)
        assert im.size == (480, 320) and im.mode == 'RGB'
        pixels[code] = im.tobytes()
        if code != 'A1':
            assert pixels[code] != raw0, code
    assert len(set(pixels.values())) == 14
    # 类别切换（同一页签号 1 的 Rec. Mode 1 vs Playback 1 等）自然不同。
    assert render_menu(tab_code='A1', root_selected=0).tobytes() != render_menu(tab_code='A2', root_selected=0).tobytes()
    with pytest.raises(ValueError):
        render_menu(layer='nope')
    with pytest.raises(ValueError):
        render_menu(tab_code='Z9')


def test_render_menu_detail_readonly_pages_pixels_and_validation():
    lens = render_menu(tab_code='A2', layer=DETAIL_LAYER, detail_item_id='lens_correction', detail_index=0)
    assert lens.size == (480, 320) and lens.mode == 'RGB'
    assert render_menu(tab_code='A2', layer=DETAIL_LAYER, detail_item_id='lens_correction', detail_index=1).tobytes() != lens.tobytes()
    assert render_menu(tab_code='A2', layer=DETAIL_LAYER, detail_item_id='lens_correction', notice=NOTICE_READ_ONLY_MOVE).tobytes() != lens.tobytes()
    # 不同组/不同页签的只读子页；最多 13 行（E-Dial Programming，窗口显示 7 行）也能画。
    for tab, parent, n in (('A1', 'hdr', 3), ('A2', 'drange_settings', 2), ('A2', 'gps', 4),
                           ('A3', 'live_view', 6), ('A3', 'electronic_level', 2),
                           ('A4', 'instant_review', 6), ('A4', 'digital_preview', 4),
                           ('A4', 'edial_programming', 13), ('A4', 'button_customization', 3),
                           ('B1', 'slideshow', 4), ('D1', 'lcd_display', 3), ('D2', 'file_no', 2)):
        a = render_menu(tab_code=tab, layer=DETAIL_LAYER, detail_item_id=parent, detail_index=0)
        b = render_menu(tab_code=tab, layer=DETAIL_LAYER, detail_item_id=parent, detail_index=n - 1)
        assert a.size == (480, 320) and a.tobytes() != b.tobytes(), (tab, parent)
        assert a.tobytes() != lens.tobytes()
    # 越界 detail_index 取模。
    assert render_menu(tab_code='D2', layer=DETAIL_LAYER, detail_item_id='file_no', detail_index=3).tobytes() == \
        render_menu(tab_code='D2', layer=DETAIL_LAYER, detail_item_id='file_no', detail_index=1).tobytes()
    for kwargs in (dict(layer=DETAIL_LAYER),
                   dict(layer=DETAIL_LAYER, detail_item_id='nope'),
                   dict(tab_code='A2', layer=DETAIL_LAYER, detail_item_id='iso_auto_setting'),
                   dict(tab_code='A4', layer=DETAIL_LAYER, detail_item_id='memory'),
                   dict(tab_code='A1', layer=DETAIL_LAYER, detail_item_id='capture'),
                   dict(tab_code='B1', layer=DETAIL_LAYER, detail_item_id='lens_correction')):
        with pytest.raises(ValueError):
            render_menu(**kwargs)


def test_render_menu_submenu_still_works_and_validates_values():
    sub = render_menu(layer=SUBMENU_LAYER, sub_selected=1)
    assert sub.size == (480, 320) and sub.mode == 'RGB'
    assert render_menu(layer=SUBMENU_LAYER, sub_selected=2).tobytes() != sub.tobytes()
    assert render_menu(layer=SUBMENU_LAYER, sub_selected=1,
                       sub_values=['JPEG', '14M', 'BETTER', 'PEF']).tobytes() != sub.tobytes()
    assert render_menu(layer=SUBMENU_LAYER, notice=NOTICE_RAW_ONLY).tobytes() != sub.tobytes()
    with pytest.raises(ValueError):
        render_menu(layer=SUBMENU_LAYER, sub_values=['RAW'])
    with pytest.raises(ValueError):
        render_menu(tab_code='A2', layer=SUBMENU_LAYER)
    # 默认（root, A1）与子菜单默认值 = HostParams 映射 + PEF。
    assert submenu_values(HostParams()) == ['RAW', '24M', 'BEST', 'PEF']
    assert root_values(None)['pixel_shift'] == 'OFF'


def test_detail_window_pure_policy_and_13row_hint(monkeypatch):
    """reviewer-v35-b Minor M3：窗口起始/行数纯函数 + E-Dial 13 行 detail_index=12 的 7 行窗口提示。"""
    assert _menu_window(6, 0) == (0, 6) and _menu_window(6, 5) == (0, 6)
    assert _menu_window(13, 0) == (0, 7) and _menu_window(13, 3) == (0, 7)
    for n in (7, 8, 13):
        for sel in range(n):
            start, shown = _menu_window(n, sel)
            assert shown <= 7 and start >= 0 and start + shown <= n
            assert start <= sel < start + shown, (n, sel, start, shown)
            assert shown == min(n, 7)
    assert _menu_window(13, 12) == (6, 7), '13 行选最后 Rotation Direction → 显示 7–13/13'
    assert _menu_window(13, 99) == (5, 7), '越界取模 99→8，窗口居中 start=5'
    assert _menu_window(13, 25) == (6, 7), '越界取模 25→12 等同显示 7–13/13'
    with pytest.raises(ValueError):
        _menu_window(0, 0)
    with pytest.raises(ValueError):
        _menu_window(5, 0, max_rows=0)

    seen = []
    orig_text = Rmod._text
    def spy(d, xy, s, *a, **k):
        seen.append(str(s))
        return orig_text(d, xy, s, *a, **k)
    monkeypatch.setattr(Rmod, '_text', spy)
    im = render_menu(tab_code='A4', layer=DETAIL_LAYER, detail_item_id='edial_programming', detail_index=12)
    assert im.size == (480, 320)
    assert 'rows 7-13/13  ·  read-only catalog  ·  MENU: back' in seen
    assert any('Rotation Direction' == s for s in seen)
    assert 'read-only' in seen and 'E-Dial Programming' in seen
    seen.clear()
    render_menu(tab_code='A4', layer=DETAIL_LAYER, detail_item_id='edial_programming', detail_index=0)
    assert 'rows 1-7/13  ·  read-only catalog  ·  MENU: back' in seen
    seen.clear()
    render_menu(tab_code='D1', layer=DETAIL_LAYER, detail_item_id='lcd_display', detail_index=0)
    assert '4WU/4WD: select  ·  read-only catalog (manual defaults)  ·  MENU: back' in seen
    assert not any('rows ' in s for s in seen)


def test_menu_restore_panel_caption_keeps_changed_suffix(tmp_path):
    """reviewer-v35-b Minor M1：panel + 宿主改值格 → 进菜单 → 退出，caption 立即保留「宿主改值格」后缀。"""
    src = RealStatusSource(tmp_path / 'x.png')
    assert src.handle_key('KEY8F') is True and src.page == 'panel' and src.panel_variant == 'A'
    assert src.set_host_param('jpeg_pixels', '14M') is True
    info = src.capture()['info']
    before = src.caption
    assert '宿主改值格' in before and 'JPEG Pixels' in before
    assert info['panel_host_overrides'] == {'jpeg_pixels': '14M'}
    assert src.handle_key('KEY90') is True and src.page == 'menu'
    assert src.handle_key('KEY90') is True and src.page == 'panel'
    assert src.caption == before, '退出菜单后无需等 capture，caption 就应带完整改值后缀'


def test_menu_enters_from_allowed_pages_and_restores_origin_state(tmp_path):
    src = RealStatusSource(tmp_path / 'x.png')
    src.capture()
    status_png = (tmp_path / 'x.png').read_bytes()
    assert src.handle_key('KEY90') is True and src.page == 'menu'
    assert src.caption == CAPTION_MENU
    for tok in ('宿主演示菜单', 'Menu P2', '印刷 p.19', 'PDF p.21', '印刷 p.20–26', 'PDF p.22–28',
                '5 类 14 页签', '宿主绘制', '非固件像素', '非真机菜单树', '非实时相机设置'):
        assert tok in src.caption, tok
    assert src.handle_key('KEY90') is True and src.page == 'status' and src.caption == CAPTION
    src.capture()
    assert (tmp_path / 'x.png').read_bytes() == status_png, '退出菜单后旧 status 像素不变'
    # panel C 变体：进出菜单保留 C 变体与 caption。
    assert src.handle_key('KEY8F') is True and src.page == 'panel' and src.panel_variant == 'A'
    assert src.handle_key('4WL') is True and src.panel_variant == 'C'
    assert src.handle_key('KEY90') is True and src.page == 'menu'
    assert src.handle_key('KEY90') is True and src.page == 'panel' and src.panel_variant == 'C'
    assert src.caption == CAPTION_PANEL_C
    # select / liveview：进入菜单再退出回原页。
    assert src.handle_key('KEY8F') is True and src.page == 'select'
    assert src.handle_key('KEY90') is True and src.page == 'menu'
    assert src.handle_key('KEY90') is True and src.page == 'select' and src.caption == CAPTION_SELECT
    assert src.handle_key('KEY8F') is True and src.page == 'status'
    assert src.handle_key('LIVE') is True and src.page == 'liveview'
    assert src.handle_key('KEY90') is True and src.page == 'menu'
    assert src.handle_key('KEY90') is True and src.page == 'liveview' and src.caption == CAPTION_LIVEVIEW
    assert src.handle_key('LIVE') is True and src.page == 'status'


def test_playback_menu_entry_restores_playback_pages_and_movie_caption(tmp_path):
    src = RealStatusSource(tmp_path / 'x.png')
    # Playback Standard：MENU 从 B1 起，退出回 pb_std，像素不变。
    assert src.handle_key('PLAY') is True and src.page == 'pb_std'
    src.capture()
    pb_png = (tmp_path / 'x.png').read_bytes()
    assert src.handle_key('KEY90') is True and src.page == 'menu'
    info = src.capture()['info']
    assert info['menu_tab'] == 'B1' and info['menu_category'] == 'playback'
    assert info['menu_category_title'] == 'Playback' and info['menu_tab_ordinal'] == 1 and info['menu_tab_count'] == 1
    assert info['root_item'] == 'slideshow' and info['root_row_count'] == 6
    assert 'print p.23-24 (PDF p.25-26)' in info['menu_manual_pages']
    assert src.caption == CAPTION_MENU
    assert src.handle_key('KEY90') is True and src.page == 'pb_std' and src.caption == CAPTION_PB_STD
    src.capture()
    assert (tmp_path / 'x.png').read_bytes() == pb_png
    # pb_select 浮层：MENU 进入/退出仍回浮层（所选下标保留）。
    assert src.handle_key('KEY8F') is True and src.page == 'pb_select'
    assert src.handle_key('4WR') is True
    sel_before = src.capture()['info']['selected']
    assert src.handle_key('KEY90') is True and src.page == 'menu'
    assert src.capture()['info']['menu_tab'] == 'B1'
    assert src.handle_key('KEY90') is True and src.page == 'pb_select' and src.caption == CAPTION_PB_SELECT
    assert src.capture()['info']['selected'] == sel_before
    assert src.handle_key('KEY8F') is True and src.page == 'pb_std'
    # Detailed · Movies：退出菜单必须恢复 Movies caption（不是 Still）与画面。
    assert src.handle_key('PLAY') is True and src.page == 'status'
    assert src.handle_key('PLAY') is True and src.page == 'pb_std'
    for k in ('KEY8F', '4WR', '4WOK', 'KEY91'):
        assert src.handle_key(k) is True, k
    assert src.page == 'pb_detail' and src._pb_detail_kind == 'movie'
    assert src.caption == CAPTION_PB_DETAIL_MOVIE and src.caption != CAPTION_PB_DETAIL
    src.capture()
    movie_png = (tmp_path / 'x.png').read_bytes()
    assert src.handle_key('KEY90') is True and src.page == 'menu'
    info = src.capture()['info']
    assert info['menu_tab'] == 'B1' and info['menu_category'] == 'playback'
    assert src.handle_key('KEY90') is True and src.page == 'pb_detail'
    assert src.caption == CAPTION_PB_DETAIL_MOVIE and src._pb_detail_kind == 'movie'
    info = src.capture()['info']
    assert info['detail_kind'] == 'movie' and info['fields_drawn'] == 28 and info['detail_part'] == 1
    assert (tmp_path / 'x.png').read_bytes() == movie_png
    # Playback 内其它键语义不变：MENU 只在进入菜单时拦截；PLAY 退出 Playback。
    assert src.handle_key('PLAY') is True and src.page == 'status' and src.caption == CAPTION


def test_menu_root_info_navigation_other_keys_and_notice(tmp_path):
    src = RealStatusSource(tmp_path / 'x.png')
    assert src.handle_key('KEY90') is True
    info = src.capture()['info']
    assert info['page'] == 'menu' and info['menu_kind'] == 'host_demo_menu'
    assert info['menu_layer'] == ROOT_LAYER and info['menu_tab'] == 'A1'
    assert info['menu_tab_title'] == 'Rec. Mode 1' and info['menu_tab_ordinal'] == 1 and info['menu_tab_count'] == 4
    assert info['menu_category'] == 'rec' and info['menu_category_title'] == 'Rec. Mode'
    assert info['menu_tab_total'] == len(MENU_TAB_ORDER) == 14
    assert info['menu_manual_pages'] == 'manual print p.20 (PDF p.22)'
    assert info['root_selected'] == 0 and info['root_item'] == 'exposure_mode' and info['root_row_count'] == 7
    assert info['sub_item'] is None and info['detail_parent'] is None and info['notice'] == ''
    assert info['example_values'] is True
    assert 'p.19' in info['source'] and 'p.21' in info['source'] and 'P2' in info['source']
    for tok in ('P2 host demo', 'print p.20-26 (PDF p.22-28)', '5 categories / 14 tabs',
                '91 top-level rows + 60 group child rows', 'E-Dial 12 exposure-mode rows',
                'D1 LCD Display', 'A3 Live View Composition Adjust.',
                'Image Capture Settings submenu edits 3 HostParams',
                'not live camera settings', 'not the real menu tree'):
        assert tok in info['menu_scope'], tok
    assert info['root_values'] == root_values(src.host_params)
    assert info['submenu_values'] == submenu_values(src.host_params)
    # 菜单页：DISP/LIVE/PLAY/AF/S1/S2/KEY91 不动作。
    for k in ('KEY8F', 'LIVE', 'PLAY', 'AF', 'S1', 'S2', 'KEY91'):
        assert src.handle_key(k) is False and src.page == 'menu' and src.caption == CAPTION_MENU, k
    # 4WOK 在无子项行（Exposure Mode）仅提示；4WD 下一行清提示；card 同样提示；capture 进子菜单。
    assert src.handle_key('4WOK') is True and src._menu.layer == ROOT_LAYER
    assert src._menu.notice == NOTICE_ENTER_OTHER
    assert src.capture()['info']['root_item'] == 'exposure_mode'
    assert src.handle_key('4WD') is True and src.capture()['info']['root_item'] == 'card'
    assert src.capture()['info']['notice'] == ''
    assert src.handle_key('4WOK') is True and src._menu.notice == NOTICE_ENTER_OTHER and src._menu.layer == ROOT_LAYER
    assert src.handle_key('4WD') is True and src.capture()['info']['root_item'] == 'capture'
    assert src.handle_key('4WU') is True and src.capture()['info']['root_item'] == 'card'
    assert src.handle_key('4WU') is True and src.capture()['info']['root_item'] == 'exposure_mode'
    assert src.handle_key('4WU') is True and src.capture()['info']['root_item'] == 'pixel_shift'
    assert src.handle_key('4WD') is True and src.capture()['info']['root_item'] == 'exposure_mode'
    assert src.handle_key('4WD') is True and src.handle_key('4WD') is True
    assert src.capture()['info']['root_item'] == 'capture'
    assert src.handle_key('4WOK') is True and src._menu.layer == SUBMENU_LAYER
    assert src.capture()['info']['menu_layer'] == SUBMENU_LAYER


def test_menu_root_tab_switching_all_categories_and_selection_reset(tmp_path):
    src = RealStatusSource(tmp_path / 'x.png')
    hp = src.host_params
    assert src.handle_key('KEY90') is True
    # 先移动/制造提示，切页签应重置到首行并清提示。
    assert src.handle_key('4WD') is True and src._menu.root_index == 1   # Memory Card Options
    assert src.handle_key('4WOK') is True and src._menu.notice == NOTICE_ENTER_OTHER
    assert src.handle_key('4WD') is True and src._menu.notice == '' and src._menu.root_index == 2
    codes = []
    for _ in range(14):
        assert src.handle_key('4WR') is True
        info = src.capture()['info']
        code = info['menu_tab']
        codes.append(code)
        title, cat_id, cat_title, ordinal, count = TAB_META[code]
        assert info['page'] == 'menu' and info['menu_layer'] == ROOT_LAYER
        assert info['menu_tab_title'] == title and info['menu_category'] == cat_id
        assert info['menu_category_title'] == cat_title, code
        assert info['menu_tab_ordinal'] == ordinal and info['menu_tab_count'] == count, code
        assert info['menu_tab_total'] == 14 and info['notice'] == ''
        assert info['root_selected'] == 0 and info['root_item'] == FIRST_ITEM[code], code
        assert info['root_row_count'] == ROW_COUNT[code], code
        assert 'manual print p.' in info['menu_manual_pages'] and 'PDF p.' in info['menu_manual_pages']
        assert info['root_values'] == tab_values(code, hp)
    assert tuple(codes) == ('A2', 'A3', 'A4', 'B1', 'C1', 'D1', 'D2', 'D3', 'D4', 'E1', 'E2', 'E3', 'E4', 'A1')
    # 4WL 反向：A1 → E4；继续左到 D4。
    assert src.handle_key('4WL') is True and src.capture()['info']['menu_tab'] == 'E4'
    assert src.capture()['info']['menu_category_title'] == 'Custom Setting'
    assert src.handle_key('4WL') is True and src.capture()['info']['menu_tab'] == 'E3'
    assert src.handle_key('4WL') is True and src.capture()['info']['menu_tab'] == 'E2'
    assert src.handle_key('4WL') is True and src.capture()['info']['menu_tab'] == 'E1'
    assert src.handle_key('4WL') is True and src.capture()['info']['menu_tab'] == 'D4'
    # 页签上 4WOK 只作用于新页签首行：D4 Pixel Mapping 无子项 → 只读提示；不回改 HostParams。
    assert src.handle_key('4WOK') is True and src._menu.layer == ROOT_LAYER and src.capture()['info']['notice'] == NOTICE_ENTER_OTHER
    assert hp.changed_keys() == ()
    # 退出回原页。
    assert src.handle_key('KEY90') is True and src.page == 'status' and src.caption == CAPTION


def test_menu_submenu_adjusts_host_params_confirm_cancel(tmp_path):
    src = RealStatusSource(tmp_path / 'x.png')
    hp = src.host_params
    assert src.handle_key('KEY90') is True
    assert src.handle_key('4WD') is True and src.handle_key('4WD') is True
    assert src.capture()['info']['root_item'] == 'capture'
    assert src.handle_key('4WOK') is True and src._menu.layer == SUBMENU_LAYER
    info = src.capture()['info']
    assert info['menu_layer'] == SUBMENU_LAYER and info['root_selected'] == 2 and info['sub_selected'] == 0
    assert info['sub_item'] == 'format' and info['submenu_values'] == ['RAW', '24M', 'BEST', 'PEF']
    assert info['detail_parent'] is None and info['detail_item'] is None
    # 子层 4WU/4WD 4 项循环；4WL/4WR 此时不切页签而改值。
    assert src.handle_key('4WU') is True and src.capture()['info']['sub_item'] == 'raw_format'
    assert src.handle_key('4WD') is True and src.capture()['info']['sub_item'] == 'format'
    # File Format: RAW -> JPEG（host_params.step）→ capture 值表/notice/overrides 同步。
    assert src.handle_key('4WR') is True and hp.value('format') == 'JPEG'
    info = src.capture()['info']
    assert info['submenu_values'][0] == 'JPEG' and info['notice'] == 'File Format: JPEG'
    assert 'format' in info['host_param_overrides'] and info['root_values']['capture'] == 'JPEG 24M'
    assert info['menu_tab'] == 'A1', '子菜单 4WR 不切页签'
    assert src.handle_key('4WL') is True and hp.value('format') == 'RAW'
    # JPEG Recorded Pixels: 24M -> 14M（4WL 再回）
    assert src.handle_key('4WD') is True and src.capture()['info']['sub_item'] == 'jpeg_pixels'
    assert src.handle_key('4WR') is True and hp.value('jpeg_pixels') == '14M'
    info = src.capture()['info']
    assert info['submenu_values'] == ['RAW', '14M', 'BEST', 'PEF']
    assert info['notice'] == 'JPEG Recorded Pixels: 14M' and info['root_values']['capture'] == 'RAW 14M'
    assert src.handle_key('4WL') is True and hp.value('jpeg_pixels') == '24M'
    # JPEG Quality: BEST -> BETTER；再选 RAW File Format：仅提示、不改值、仍可 4WOK 确认。
    assert src.handle_key('4WD') is True and src.capture()['info']['sub_item'] == 'jpeg_quality'
    assert src.handle_key('4WR') is True and hp.value('jpeg_quality') == 'BETTER'
    assert src.handle_key('4WD') is True and src.capture()['info']['sub_item'] == 'raw_format'
    before = submenu_values(hp)
    assert src.handle_key('4WR') is True and hp.value('format') == 'RAW' and submenu_values(hp) == before
    info = src.capture()['info']
    assert info['notice'] == NOTICE_RAW_ONLY and info['submenu_values'] == before
    # 4WOK 确认 → 回 root + confirmed 提示（保持 root 选中 capture）。
    assert src.handle_key('4WOK') is True and src._menu.layer == ROOT_LAYER
    info = src.capture()['info']
    assert info['menu_layer'] == ROOT_LAYER and info['root_selected'] == 2
    assert 'confirmed' in info['notice'] and 'RAW File Format' in info['notice']
    assert info['sub_item'] is None
    # 再进子菜单：sub_index 复位 0、旧 notice 清掉。
    assert src.handle_key('4WOK') is True and src._menu.layer == SUBMENU_LAYER
    assert src.capture()['info']['sub_selected'] == 0 and src.capture()['info']['notice'] == ''
    # 子菜单 MENU：取消回 root（不退出菜单页）；再 MENU 退出回 status；HostParams 改动保留。
    assert src.handle_key('KEY90') is True and src.page == 'menu' and src._menu.layer == ROOT_LAYER
    assert src.capture()['info']['notice'] == ''
    assert src.handle_key('KEY90') is True and src.page == 'status' and src.caption == CAPTION
    assert hp.value('format') == 'RAW' and hp.value('jpeg_pixels') == '24M' and hp.value('jpeg_quality') == 'BETTER'
    # 菜单改动是宿主参数：重绘 status/panel 也沿用同一 HostParams（非固件、changed-only）。
    info = src.capture()['info']
    assert info['host_params']['jpeg_quality'] == 'BETTER'
    assert 'jpeg_quality' in info['host_param_overrides']


def test_menu_readonly_detail_flow_never_changes_host_params(tmp_path):
    src = RealStatusSource(tmp_path / 'x.png')
    hp = src.host_params; before = hp.status_values()
    assert src.handle_key('KEY90') is True
    assert src.handle_key('4WR') is True, 'A1→A2'
    assert src.capture()['info']['menu_tab'] == 'A2'
    assert src.handle_key('4WOK') is True, 'Lens Correction 组→只读子页'
    info = src.capture()['info']
    assert info['menu_layer'] == DETAIL_LAYER and info['menu_tab'] == 'A2' and info['root_selected'] == 0
    assert info['detail_parent'] == 'lens_correction' and info['detail_parent_label'] == 'Lens Correction'
    assert info['detail_rows'] == ['Distortion Correction', 'Peripheral Illumin. Corr.', 'Lat-Chromatic-Ab Adj', 'Diffraction Correction']
    assert info['detail_values'] == ['Off', 'Off', 'On', 'On']
    assert info['detail_selected'] == 0 and info['detail_item'] == 'distortion_correction'
    assert info['root_item'] == 'lens_correction' and info['sub_item'] is None and info['notice'] == ''
    # 只读页 4WU/4WD 选子项并循环；4WL/4WR/4WOK 只提示，不改值、不换层/页签。
    assert src.handle_key('4WU') is True and src.capture()['info']['detail_item'] == 'diffraction_correction'
    assert src.handle_key('4WD') is True and src.capture()['info']['detail_item'] == 'distortion_correction'
    for k, notice in (('4WR', NOTICE_READ_ONLY_MOVE), ('4WL', NOTICE_READ_ONLY_MOVE), ('4WOK', NOTICE_READ_ONLY_CHILD)):
        assert src.handle_key(k) is True, k
        info = src.capture()['info']
        assert info['notice'] == notice and info['menu_layer'] == DETAIL_LAYER, k
        assert info['menu_tab'] == 'A2' and info['detail_selected'] == 0, k
        assert hp.status_values() == before
    assert src.handle_key('4WD') is True and src.capture()['info']['notice'] == ''
    # MENU：只读页 → 根页（保持 A2/lens 选中）；再次 MENU → 原页。
    assert src.handle_key('KEY90') is True and src.page == 'menu' and src._menu.layer == ROOT_LAYER
    info = src.capture()['info']
    assert info['menu_layer'] == ROOT_LAYER and info['menu_tab'] == 'A2' and info['root_item'] == 'lens_correction'
    assert info['detail_parent'] is None and info['detail_item'] is None and info['detail_rows'] == [] and info['detail_values'] == []
    assert src.handle_key('4WD') is True and src.capture()['info']['root_item'] == 'drange_settings'
    assert src.handle_key('4WOK') is True and src._menu.layer == DETAIL_LAYER
    info = src.capture()['info']
    assert info['detail_parent'] == 'drange_settings' and info['detail_rows'] == ['Highlight Correction', 'Shadow Correction']
    assert info['detail_values'] == ['Auto', 'Auto']
    assert src.handle_key('KEY90') is True and src._menu.layer == ROOT_LAYER and src._menu.root_index == 1
    assert src.handle_key('KEY90') is True and src.page == 'status' and src.caption == CAPTION
    assert hp.status_values() == before and hp.changed_keys() == ()
    # 退出后状态屏像素与进入前完全一致（只读目录无副作用）。
    assert src.capture()['info']['host_params'] == before


def test_menu_help_context_and_legend_for_p2(tmp_path):
    src = RealStatusSource(tmp_path / 'x.png')
    title, body = src.key_help_text()
    assert 'Status Screen' in title and 'MENU → 宿主演示菜单' in body
    assert '4WU 上' in body and '4WD 下' in body
    # v35 P2 常驻图例（reviewer-v35-b M1）：必须描述 P2 语义，不能仍是 P1 口径。
    legend = REALSCREEN_KEY_LEGEND
    assert legend in body
    assert 'MENU（KEY90）：Status / Control Panel / selection / Live View 页进入宿主演示菜单（A1 起）' in legend
    assert 'Playback 内也进入（B1 起，退出回原回放页/movie caption）' in legend
    assert '4WU 上 / 4WD 下：菜单选行/detail 选子项' in legend
    assert 'Control Panel 切 A/LV/C；菜单根页切 14 页签' in legend
    assert '菜单根页切 14 页签' in legend and 'detail 仅提示只读' in legend and '打开只读 detail' in legend
    assert 'Menu 子菜单改值' not in legend and 'Menu 根页进 Image Capture Settings 子菜单/子菜单确认' not in legend
    assert 'MENU 仅固件键' not in body and 'MENU 仅固件' not in body
    assert '4WU 上 / 4WD 下：宿主演示菜单页选条目/子项' not in legend
    assert '4WOK：Menu 根页进 Image Capture Settings 子菜单/子菜单确认' not in legend
    assert '4WOK：根页进 Image Capture Settings 子菜单/打开只读 detail/无子项提示；子菜单确认；Playback 浮层确认。' in legend
    # 根页帮助（A1）。
    assert src.handle_key('KEY90') is True
    title, body = src.key_help_text()
    assert 'Menu（宿主演示菜单 P2）· Rec. Mode 1' in title
    for tok in ('宿主演示菜单 P2', '5 类 14 页签只读目录', '印刷 p.20–26/PDF p.22–28 的 5 类 14 页签只读目录',
                '非真机菜单树/非实时设置/非固件像素', '4WL/4WR 切页签',
                '14 页签跨类别循环', '替代真机 Q/R 的宿主演示',
                '4WOK 进 Image Capture Settings 子菜单或只读组子页/提示', 'MENU 退出回原页'):
        assert tok in body, tok
    # 子菜单帮助。
    for _ in range(2):
        assert src.handle_key('4WD') is True
    assert src.capture()['info']['root_item'] == 'capture'
    assert src.handle_key('4WOK') is True
    title, body = src.key_help_text()
    assert 'Image Capture Settings 子菜单' in title and '4WL/4WR 改值' in body
    assert 'File Format / JPEG Recorded Pixels / JPEG Quality 接宿主参数' in body and 'RAW File Format 仅 PEF 示例' in body
    assert '4WOK 确认回根页；MENU 取消回根页' in body
    # 只读子页帮助（A2 Lens Correction）。
    assert src.handle_key('KEY90') is True and src._menu.layer == ROOT_LAYER
    assert src.handle_key('4WR') is True and src._menu.tab_code == 'A2'
    assert src.handle_key('4WOK') is True and src._menu.layer == DETAIL_LAYER
    title, body = src.key_help_text()
    assert '只读目录 · Lens Correction' in title
    assert '只读目录子页 Lens Correction' in body and '非实时相机设置' in body
    assert '4WU/4WD 选子项（循环）' in body and '4WL/4WR/4WOK 仅提示只读不改值' in body
    assert 'MENU 返回根页' in body
    assert src.handle_key('KEY90') is True and src._menu.layer == ROOT_LAYER
    assert src.handle_key('KEY90') is True and src.page == 'status'
    # 帮助切换：只读页 MENU 已回根（上面已退出到 status）；再验证 Playback 帮助提到 B1 菜单。
    assert src.handle_key('PLAY') is True and src.page == 'pb_std'
    title, body = src.key_help_text()
    assert 'Playback · Standard' in title
    assert 'MENU → 宿主演示菜单（从 Playback 分类 B1 起；退出回原回放页）' in body


def test_menu_png_roundtrip_tabs_detail_and_determinism(tmp_path):
    src = RealStatusSource(tmp_path / 'x.png')
    assert src.handle_key('KEY90') is True
    cap = src.capture()
    assert cap['kind'] == 'image' and cap['path'] == str(tmp_path / 'x.png')
    im = Image.open(tmp_path / 'x.png')
    assert im.size == (480, 320) and im.mode == 'RGB'
    assert cap['size'] == im.size
    a1_png = (tmp_path / 'x.png').read_bytes()
    # 切页签 A2 后 PNG 变化；切回 A1 与最初字节相同（确定性、无残留状态）。
    assert src.handle_key('4WR') is True
    assert src.capture()['info']['menu_tab'] == 'A2'
    a2_png = (tmp_path / 'x.png').read_bytes()
    assert a2_png != a1_png
    assert src.handle_key('4WOK') is True
    src.capture()
    detail_png = (tmp_path / 'x.png').read_bytes()
    info = src.capture()['info']
    assert info['menu_layer'] == DETAIL_LAYER and info['detail_parent'] == 'lens_correction'
    assert detail_png != a2_png and detail_png != a1_png
    assert src.handle_key('KEY90') is True and src.handle_key('4WL') is True, 'detail→root→A1'
    assert src.handle_key('KEY91') is False, '菜单页其它键忽略'
    assert src.capture()['info']['notice'] == ''
    assert (tmp_path / 'x.png').read_bytes() == a1_png
    # 子菜单仍可切回并写 PNG；退出恢复原 status 像素。
    assert src.handle_key('4WD') is True and src.handle_key('4WD') is True and src.handle_key('4WOK') is True
    assert src.capture()['info']['menu_layer'] == SUBMENU_LAYER
    sub_png = (tmp_path / 'x.png').read_bytes()
    assert sub_png != a1_png and sub_png != a2_png and sub_png != detail_png
    assert src.handle_key('KEY90') is True and src.handle_key('KEY90') is True and src.page == 'status'
