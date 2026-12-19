# -*- coding: utf-8 -*-
"""v35.0 Phase B（Menu P2）：hostmenu 5 类 14 页签目录、只读子项与状态模型回归。"""

import pytest

from k3ii.ui.hostmenu import (
    NOTICE_ENTER_OTHER, NOTICE_RAW_ONLY, NOTICE_READ_ONLY_CHILD, NOTICE_READ_ONLY_MOVE,
    ROOT_ITEMS, ROOT_LAYER, SUBMENU_ITEMS, SUBMENU_LAYER, DETAIL_LAYER, CATEGORIES, MENU_TABS,
    MENU_TAB_ORDER, LAYERS, HostMenuModel, root_values, submenu_values, tab_values,
    detail_children, detail_values, category_for_tab, item_default_display,
)
from k3ii.ui.hostparams import HostParams

EXPECTED_TABS = {
    "A1": ("Exposure Mode", "Memory Card Options", "Image Capture Settings", "AF Assist Light",
           "Digital Filter", "HDR Capture", "Pixel Shift Resolution"),
    "A2": ("Lens Correction", "D-Range Settings", "ISO AUTO Setting", "High-ISO NR",
           "Slow Shutter Speed NR", "Program Line", "GPS"),
    "A3": ("Live View", "Electronic Level", "Horizon Correction",
           "AA Filter Simulator", "Shake Reduction", "Input Focal Length"),
    "A4": ("Instant Review", "Digital Preview", "E-Dial Programming",
           "Button Customization", "Memory", "Save USER Mode"),
    "B1": ("Slideshow", "Quick Zoom", "Highlight Alert", "Auto Image Rotation",
           "Protect All Images", "Delete All Images"),
    "C1": ("Exposure Setting", "Memory Card Options", "Movie Capture Settings",
           "Recording Sound Level", "Digital Filter", "HDR Capture", "Movie SR"),
    "D1": ("Language/W", "Date Adjustment", "World Time", "Text Size", "Sound Effects",
           "LCD Display", "LCD Display Settings"),
    "D2": ("USB Connection", "HDMI Out", "Folder Name", "Create New Folder", "File Name",
           "File No.", "Copyright Information"),
    "D3": ("Flicker Reduction", "Auto Power Off", "Select Battery", "Wireless Memory Card", "Reset"),
    "D4": ("Pixel Mapping", "Dust Alert", "Dust Removal", "Sensor Cleaning", "Format",
           "Firmware Info/Options"),
    "E1": ("1. EV Steps", "2. Sensitivity Steps", "3. Meter Operating Time",
           "4. AE-L with AF Locked", "5. Link AE and AF Point", "6. Auto EV Compensation",
           "7. Bulb (B) Mode Options"),
    "E2": ("8. Bracketing Order", "9. One-Push Bracketing", "10. WB Adjustable Range",
           "11. WB When Using Flash", "12. AWB in Tungsten Light",
           "13. Color Temperature Steps", "14. Superimpose AF Area"),
    "E3": ("15. AF.S Setting", "16. 1st Frame Action in AF.C", "17. Action in AF.C Continuous",
           "18. Hold AF Status", "19. AF with Remote Control", "20. Color Space",
           "21. LCD Panel Illumination"),
    "E4": ("22. Save Rotation Info", "23. Save Menu Location", "24. Catch-in Focus",
           "25. AF Fine Adjustment", "26. Using Aperture Ring", "Reset Custom Functions"),
}

# 含组内子项的 14 个顶层行（A1 capture 是可调子菜单，其余 13 个是只读 detail 组）。
# m106 对照 PDF 渲染页纠正层级：Composition Adjust. 属 A3 Live View；Rotation Direction 属 A4
# E-Dial Programming（连同 12 个曝光模式行=13 子项）；D1 的 LCD Display 是组。
GROUPS = {
    ("A1", "capture"): 4, ("A1", "hdr"): 3, ("A2", "lens_correction"): 4, ("A2", "drange_settings"): 2,
    ("A2", "gps"): 4, ("A3", "live_view"): 6, ("A3", "electronic_level"): 2,
    ("A4", "instant_review"): 6, ("A4", "digital_preview"): 4, ("A4", "edial_programming"): 13,
    ("A4", "button_customization"): 3, ("B1", "slideshow"): 4, ("D1", "lcd_display"): 3,
    ("D2", "file_no"): 2,
}

# reviewer-v35-b Minor M2：14 个含组子项顶层行中除 A1 capture（可调子菜单）外的 13 个只读 detail 组，
# 全部子项标签 + 默认值逐项 golden（与 _analysis/m106_manual_menu_p2_extract.md 对照）。
EXPECTED_DETAILS = {
    ("A1", "hdr"): (["HDR Capture", "Exposure Bracket Value", "Auto Align"], ["Off", "+/-2EV", "On"]),
    ("A2", "lens_correction"): (["Distortion Correction", "Peripheral Illumin. Corr.", "Lat-Chromatic-Ab Adj", "Diffraction Correction"], ["Off", "Off", "On", "On"]),
    ("A2", "drange_settings"): (["Highlight Correction", "Shadow Correction"], ["Auto", "Auto"]),
    ("A2", "gps"): (["GPS Logging", "ASTROTRACER", "Calibration", "Additional Settings"], ["15sec./1hr./SD1", "Off", "-", "On/On"]),
    ("A3", "live_view"): (["Contrast AF", "Focus Peaking", "Grid Display", "Histogram Display", "Highlight Alert", "Composition Adjust."], ["Face Detection", "Off", "Off", "Off", "Off", "Off"]),
    ("A3", "electronic_level"): (["Viewfinder", "Live View"], ["Off", "On"]),
    ("A4", "instant_review"): (["Display Time", "Zoom Review", "Save RAW Data", "Delete", "Histogram Display", "Highlight Alert"], ["1sec.", "On", "On", "On", "Off", "Off"]),
    ("A4", "digital_preview"): (["Zoom Review", "Save Preview Image", "Histogram Display", "Highlight Alert"], ["On", "On", "Off", "Off"]),
    ("A4", "edial_programming"): (["P", "Sv", "Tv", "Av", "TAv", "M", "B", "X", "[movie-camera icon] P", "[movie-camera icon] Av", "[movie-camera icon] TAv", "[movie-camera icon] M", "Rotation Direction"], ["Tv, Av, ->P", "-, ISO, -", "Tv, -, -", "-, Av, -", "Tv, Av, P LINE", "Tv, Av, P LINE", "-, Av, -", "-, Av, -", "-, -, -", "-, Av, P LINE", "Tv, Av, P LINE", "Tv, Av, P LINE", "Rotate Right"]),
    ("A4", "button_customization"): (["RAW/Fx Button", "AF Button", "Preview Dial"], ["One Push File Format", "Enable AF1", "Optical Preview"]),
    ("B1", "slideshow"): (["Display Duration", "Screen Effect", "Repeat Playback", "Auto Movie Playback"], ["3sec.", "Off", "Off", "On"]),
    ("D1", "lcd_display"): (["Guide Display", "Auto Screen Rotation", "Display Color"], ["On", "On", "1"]),
    ("D2", "file_no"): (["Sequential Numbering", "Reset File Number"], ["On", "-"]),
}


def test_catalog_covers_manual_p22_28_tabs_rows_and_is_ascii():
    """手册 Menu List p.22–28（印刷 p.20–26）：5 类 14 页签 / 91 顶层行 / 60 组内行（m106 复核）；B2 不存在。"""
    assert len(CATEGORIES) == 5 and len(MENU_TAB_ORDER) == 14
    assert MENU_TAB_ORDER == ('A1', 'A2', 'A3', 'A4', 'B1', 'C1',
                             'D1', 'D2', 'D3', 'D4', 'E1', 'E2', 'E3', 'E4')
    assert "B2" not in MENU_TAB_ORDER, "手册菜单表此版只有 B1（无 B2 表）"
    assert tuple(tuple(cat['tabs']) for cat in CATEGORIES) == (
        ('A1', 'A2', 'A3', 'A4'), ('B1',), ('C1',), ('D1', 'D2', 'D3', 'D4'),
        ('E1', 'E2', 'E3', 'E4'))
    assert [cat['glyph'] for cat in CATEGORIES] == [0, 1, 2, 3, 4]
    assert [cat['title'] for cat in CATEGORIES] == ['Rec. Mode', 'Playback', 'Movie', 'Set-up', 'Custom Setting']
    assert len(ROOT_ITEMS) == len(MENU_TABS['A1']['items']) == 7
    # 既有 6 项示例 + Exposure Mode（手册 *1 条件项）插在表首，P1 id 全保留。
    assert tuple(it['label'] for it in ROOT_ITEMS) == EXPECTED_TABS['A1']
    assert [it['id'] for it in ROOT_ITEMS] == ['exposure_mode', 'card', 'capture', 'af_assist',
                                               'digital_filter', 'hdr', 'pixel_shift']
    assert ROOT_ITEMS[0].get('conditional') is True
    assert ROOT_ITEMS[2]['submenu'] == SUBMENU_LAYER and ROOT_ITEMS[2]['children'] == SUBMENU_ITEMS
    assert tuple(it['label'] for it in SUBMENU_ITEMS) == (
        "File Format", "JPEG Recorded Pixels", "JPEG Quality", "RAW File Format")
    assert [it.get('host_key') for it in SUBMENU_ITEMS] == ['format', 'jpeg_pixels', 'jpeg_quality', None]
    assert SUBMENU_ITEMS[3]['value'] == 'PEF' and 'host_key' not in SUBMENU_ITEMS[3]
    total = children = 0
    seen_groups = {}
    for code in MENU_TAB_ORDER:
        tab = MENU_TABS[code]
        items = tab['items']
        assert tuple(it['label'] for it in items) == EXPECTED_TABS[code], code
        assert tab['ordinal'] == category_for_tab(code)['tabs'].index(code) + 1
        assert "manual print p." in tab["pages"] and "PDF p." in tab["pages"]
        ids = [it['id'] for it in items]
        assert len(set(ids)) == len(ids), code
        total += len(items)
        for it in items:
            assert it['label'].isascii() and it['label'].strip() == it['label']
            if it.get('children'):
                seen_groups[(code, it['id'])] = len(it['children'])
                children += len(it['children'])
                cids = [c['id'] for c in it['children']]
                assert len(set(cids)) == len(cids)
                for ch in it['children']:
                    assert ch['label'].isascii() and ch['label'].strip() == ch['label']
                    assert str(ch.get('default', '-')).isascii()
            else:
                assert 'submenu' not in it
                assert str(it.get('default', '-')).isascii()
    assert total == 91 and children == 60, (total, children)
    assert seen_groups == GROUPS
    # 所有提示/页签/类别名 ASCII（PIL Arial 画面不会出现缺字框）。
    for text in (NOTICE_ENTER_OTHER, NOTICE_READ_ONLY_CHILD, NOTICE_READ_ONLY_MOVE, NOTICE_RAW_ONLY):
        assert text.isascii() and len(text) <= 60
    for tab in MENU_TABS.values():
        assert tab['title'].isascii() and tab['pages'].isascii()
    for cat in CATEGORIES:
        assert cat['title'].isascii() and cat['id'].isascii()


def test_root_and_submenu_values_follow_host_params():
    hp = HostParams()
    assert root_values(None) == {'exposure_mode': 'P', 'card': '1', 'capture': 'RAW 24M',
                                'af_assist': 'ON', 'digital_filter': 'OFF', 'hdr': 'OFF',
                                'pixel_shift': 'OFF'}
    assert root_values(hp) == {'exposure_mode': 'P', 'card': '1', 'capture': 'RAW 24M',
                              'af_assist': 'ON', 'digital_filter': 'OFF', 'hdr': 'HDR AUTO',
                              'pixel_shift': 'OFF'}
    assert submenu_values(hp) == ['RAW', '24M', 'BEST', 'PEF']
    assert hp.step('format', 1) and hp.step('jpeg_pixels', 1) and hp.step('jpeg_quality', 1)
    assert submenu_values(hp) == ['JPEG', '14M', 'BETTER', 'PEF']
    assert root_values(hp)['capture'] == 'JPEG 14M'
    assert hp.step('filter', 1) and root_values(hp)['hdr'] == hp.value('filter')


def test_tab_values_defaults_and_groups_for_non_a1_tabs():
    a2 = tab_values('A2')
    assert a2['lens_correction'] == '4 subitems' and a2['drange_settings'] == '2 subitems'
    assert a2['iso_auto_setting'] == 'ISO 100 to ISO 3200/Standard'
    assert a2['program_line'] == 'Normal' and a2['gps'] == '4 subitems'
    a3 = tab_values('A3')
    assert a3['live_view'] == '6 subitems' and a3['electronic_level'] == '2 subitems'
    assert a3['horizon_correction'] == 'Off' and a3['input_focal_length'] == '35mm'
    assert 'composition_adjust' not in a3, 'Composition Adjust. 是 Live View 组内子项，不是 A3 顶层行'
    a4 = tab_values('A4')
    assert a4['instant_review'] == '6 subitems' and a4['digital_preview'] == '4 subitems'
    assert a4['edial_programming'] == '13 subitems' and a4['button_customization'] == '3 subitems'
    assert 'rotation_direction' not in a4, 'Rotation Direction 是 E-Dial Programming 组内子项，不是 A4 顶层行'
    assert a4['memory'] == '-' and a4['save_user_mode'] == '-'
    b1 = tab_values('B1')
    assert b1['slideshow'] == '4 subitems' and b1['quick_zoom'] == 'Off'
    assert b1['protect_all_images'] == '-' and b1['delete_all_images'] == '-'
    assert tab_values('C1')['movie_capture_settings'] == '[FullHD]/30p'
    d1 = tab_values('D1')
    assert d1['lcd_display'] == '3 subitems' and d1['lcd_display_settings'] == '0'
    assert tab_values('D2')['file_no'] == '2 subitems'
    assert tab_values('E1')['ev_steps'] == '1/3 EV Steps'
    assert tab_values('E2')['wb_when_using_flash'] == 'Auto White Balance'
    assert tab_values('E3')['first_frame_afc'] == 'Release-priority'
    assert tab_values('E4')['save_menu_location'] == 'Reset Menu Location'
    # 除 A1 外都不跟 HostParams 变化；未知页签报错。
    hp = HostParams(); hp.step('format', 1)
    assert tab_values('A2', hp) == a2
    with pytest.raises(ValueError):
        tab_values('Z9')
    assert item_default_display(ROOT_ITEMS[0]) == 'P'


def test_detail_children_values_and_validation():
    inspected = set()
    for (tab, gid), (labels, values) in EXPECTED_DETAILS.items():
        children = detail_children(tab, gid)
        assert [ch['label'] for ch in children] == labels, (tab, gid)
        assert detail_values(tab, gid) == values, (tab, gid)
        inspected.add((tab, gid))
    assert inspected == {k for k in GROUPS if k != ('A1', 'capture')}
    assert detail_children('A1', 'capture') == (), 'capture 是 image_capture 子菜单，不是只读 detail 父项'
    assert detail_children('A2', 'lens_correction') == (
        {'id': 'distortion_correction', 'label': 'Distortion Correction', 'default': 'Off'},
        {'id': 'peripheral_illumin', 'label': 'Peripheral Illumin. Corr.', 'default': 'Off'},
        {'id': 'lat_chromatic_ab_adj', 'label': 'Lat-Chromatic-Ab Adj', 'default': 'On'},
        {'id': 'diffraction_correction', 'label': 'Diffraction Correction', 'default': 'On'},
    )
    assert detail_values('A2', 'lens_correction') == ['Off', 'Off', 'On', 'On']
    assert tuple(ch['label'] for ch in detail_children('B1', 'slideshow')) == (
        'Display Duration', 'Screen Effect', 'Repeat Playback', 'Auto Movie Playback')
    assert detail_values('B1', 'slideshow') == ['3sec.', 'Off', 'Off', 'On']
    assert [ch['label'] for ch in detail_children('A4', 'instant_review')] == [
        'Display Time', 'Zoom Review', 'Save RAW Data', 'Delete', 'Histogram Display', 'Highlight Alert']
    # m106 对照 PDF 渲染页：E-Dial Programming 下有 12 个曝光模式行 + Rotation Direction（13 行）。
    edial = detail_children('A4', 'edial_programming')
    assert len(edial) == 13
    assert [ch['label'] for ch in edial] == [
        'P', 'Sv', 'Tv', 'Av', 'TAv', 'M', 'B', 'X',
        '[movie-camera icon] P', '[movie-camera icon] Av',
        '[movie-camera icon] TAv', '[movie-camera icon] M', 'Rotation Direction']
    assert detail_values('A4', 'edial_programming') == [
        'Tv, Av, ->P', '-, ISO, -', 'Tv, -, -', '-, Av, -', 'Tv, Av, P LINE',
        'Tv, Av, P LINE', '-, Av, -', '-, Av, -', '-, -, -', '-, Av, P LINE',
        'Tv, Av, P LINE', 'Tv, Av, P LINE', 'Rotate Right']
    assert detail_children('A4', 'rotation_direction') == (), 'Rotation Direction 不再是 A4 顶层项'
    ld = detail_children('D1', 'lcd_display')
    assert [ch['label'] for ch in ld] == ['Guide Display', 'Auto Screen Rotation', 'Display Color']
    assert detail_values('D1', 'lcd_display') == ['On', 'On', '1']
    assert detail_children('A1', 'hdr') and detail_values('A1', 'hdr') == ['Off', '+/-2EV', 'On']
    assert detail_children('D2', 'file_no') and detail_values('D2', 'file_no') == ['On', '-']
    assert detail_children('A1', 'nope') == () and detail_children('nope', 'x') == ()
    assert detail_values('A3', 'live_view') == ['Face Detection', 'Off', 'Off', 'Off', 'Off', 'Off']
    assert detail_children('A3', 'live_view')[-1]['label'] == 'Composition Adjust.'


def test_model_init_metadata_and_invalid_arguments():
    m = HostMenuModel()
    assert m.layer == ROOT_LAYER and m.tab_code == 'A1' and m.root_index == 0 and m.sub_index == 0
    assert m.detail_item_id is None and m.detail_index == 0 and m.notice == ''
    assert m.current_item()['id'] == 'exposure_mode' and m.current_tab()['title'] == 'Rec. Mode 1'
    assert m.current_category()['id'] == 'rec' and m.category_tabs() == ('A1', 'A2', 'A3', 'A4')
    assert m.tab_ordinal() == 1 and m.tab_count() == 4 and len(m.root_items()) == 7
    assert m.detail_children() == ()
    m = HostMenuModel(tab='E3', root_index=99)
    assert m.current_category()['title'] == 'Custom Setting' and m.tab_ordinal() == 3 and m.tab_count() == 4
    assert m.root_index == 99 % 7 and m.current_item()['id'] == 'first_frame_afc'
    assert HostMenuModel(tab='B1').tab_count() == 1
    for kwargs in ({'layer': 'nope'}, {'tab': 'nope'}, {'layer': DETAIL_LAYER},
                   {'layer': SUBMENU_LAYER, 'tab': 'A2'}):
        with pytest.raises(ValueError):
            HostMenuModel(**kwargs)
    assert set(LAYERS) == {'root', 'image_capture', 'detail'}


def test_m106_pdf_hierarchy_category_totals_and_edial_rotation_wrap():
    """m106 对照 PDF 渲染页：各类别顶层/组内计数；A4 E-Dial 13 行只读并与 Rotation Direction 循环。"""
    totals = {}
    for code in MENU_TAB_ORDER:
        cid = category_for_tab(code)['id']
        t, c = totals.get(cid, (0, 0))
        items = MENU_TABS[code]['items']
        totals[cid] = (t + len(items), c + sum(len(it.get('children', ())) for it in items))
    assert totals == {'rec': (26, 51), 'playback': (6, 4), 'movie': (7, 0),
                      'setup': (25, 5), 'custom': (27, 0)}
    assert tuple(sum(v[i] for v in totals.values()) for i in (0, 1)) == (91, 60)
    # 手风琴组 A4 第 3 项：4WOK → 只读 E-Dial 13 行；4WU 从 P 回绕到 Rotation Direction。
    hp = HostParams(); before = hp.status_values()
    m = HostMenuModel(tab='A4', root_index=2)
    assert m.current_item()['id'] == 'edial_programming'
    assert m.enter() == 'detail' and m.layer == DETAIL_LAYER and m.detail_index == 0
    assert m.current_item()['label'] == 'P' and m.current_item()['default'] == 'Tv, Av, ->P'
    assert m.move(-1) == 12 and m.current_item()['label'] == 'Rotation Direction'
    assert m.current_item()['default'] == 'Rotate Right'
    assert m.move(1) == 0 and m.current_item()['id'] == 'edial_p'
    assert m.adjust(hp, 1) is False and m.notice == NOTICE_READ_ONLY_MOVE
    assert m.enter() == 'readonly' and m.notice == NOTICE_READ_ONLY_CHILD
    assert hp.status_values() == before and hp.changed_keys() == ()
    assert m.back() == 'root' and m.layer == ROOT_LAYER and m.root_index == 2


def test_tab_switching_cycles_14_tabs_only_from_root_and_resets_selection():
    m = HostMenuModel()
    m.move(3); m.notice = 'x'
    seen = []
    for _ in range(14):
        seen.append(m.switch_tab(1))
    assert tuple(seen) == ('A2', 'A3', 'A4', 'B1', 'C1', 'D1', 'D2', 'D3', 'D4', 'E1', 'E2', 'E3', 'E4', 'A1')
    assert m.tab_code == 'A1' and m.root_index == 0 and m.notice == ''
    assert m.switch_tab(-1) == 'E4' and m.tab_ordinal() == 4 and m.tab_count() == 4
    assert m.switch_tab(-1) == 'E3' and m.switch_tab(-3) == 'D4'
    # 从 Playback 进入时起点 B1；左右越界跨类别（C1 / A4）。
    b = HostMenuModel(tab='B1')
    assert b.switch_tab(1) == 'C1' and b.switch_tab(-1) == 'B1' and b.switch_tab(-1) == 'A4'
    # 子菜单/detail 不允许切页签：必须 MENU 回 root。
    s = HostMenuModel(layer=SUBMENU_LAYER)
    assert s.switch_tab(1) is None and s.tab_code == 'A1' and s.layer == SUBMENU_LAYER
    d = HostMenuModel(tab='A2'); d.move(1); assert d.move(1) == 2; assert d.root_index == 2
    d.root_index = 0; assert d.enter() == 'detail'
    assert d.switch_tab(1) is None and d.layer == DETAIL_LAYER and d.tab_code == 'A2'
    # switch_tab 一并归零 sub/detail 索引（reviewer N3）；back 后再切也不残留旧索引。
    s2 = HostMenuModel(layer=SUBMENU_LAYER, sub_index=2)
    assert s2.back() == 'root' and s2.switch_tab(1) == 'A2' and s2.sub_index == 0
    assert s2.detail_index == 0 and s2.detail_item_id is None


def test_root_enter_classifies_submenu_detail_notice_across_all_91_rows():
    counts = {'submenu': 0, 'detail': 0, 'notice': 0}
    submenu_labels = []
    detail_groups = []
    for code in MENU_TAB_ORDER:
        n = len(MENU_TABS[code]['items'])
        for i in range(n):
            m = HostMenuModel(tab=code, root_index=i)
            item = m.current_item()
            res = m.enter()
            counts[res] += 1
            if res == 'submenu':
                submenu_labels.append((code, item['label']))
                assert m.layer == SUBMENU_LAYER and m.tab_code == 'A1' and m.sub_index == 0 and m.notice == ''
            elif res == 'detail':
                detail_groups.append((code, item['id']))
                assert m.layer == DETAIL_LAYER and m.detail_item_id == item['id'] and m.detail_index == 0
                assert len(m.detail_children()) == len(item['children'])
                assert m.current_item() == item['children'][0] and m.notice == ''
            else:
                assert res == 'notice' and m.layer == ROOT_LAYER and m.notice == NOTICE_ENTER_OTHER
    assert counts == {'submenu': 1, 'detail': 13, 'notice': 77}, counts
    assert submenu_labels == [('A1', 'Image Capture Settings')]
    assert detail_groups == [k for k in GROUPS if k != ('A1', 'capture')]


def test_detail_move_wrap_readonly_and_back_clear_notice():
    hp = HostParams()
    m = HostMenuModel(tab='A2')
    assert m.root_index == 0 and m.enter() == 'detail' and m.detail_item_id == 'lens_correction'
    assert [m.current_item()['label'] for _ in range(1)] == ['Distortion Correction']
    assert m.move(1) == 1 and m.current_item()['label'] == 'Peripheral Illumin. Corr.'
    assert m.move(2) == 3 and m.current_item()['label'] == 'Diffraction Correction'
    assert m.move(1) == 0 and m.move(-1) == 3, 'detail 4 项循环'
    assert m.enter() == 'readonly' and m.layer == DETAIL_LAYER and m.detail_index == 3
    assert m.notice == NOTICE_READ_ONLY_CHILD
    before = list(detail_values('A2', 'lens_correction'))
    assert m.adjust(hp, 1) is False and m.layer == DETAIL_LAYER and m.notice == NOTICE_READ_ONLY_MOVE
    assert detail_values('A2', 'lens_correction') == before
    assert m.move(2) == 1 and m.notice == '', '移动清提示'
    assert m.back() == 'root' and m.layer == ROOT_LAYER and m.detail_item_id is None
    assert m.detail_index == 0 and m.notice == '' and m.tab_code == 'A2' and m.root_index == 0
    # 只读 detail 不碰 HostParams 任何值。
    assert hp.changed_keys() == ()
    # 子菜单里的 MENU：取消回 root；root 的 enter 仍按当前页签目录；detail 里 back 不退出菜单。
    m = HostMenuModel(tab='A1', root_index=2)
    assert m.enter() == 'submenu' and m.back() == 'root' and m.enter() == 'submenu' and m.back() == 'root'
    assert m.back() == 'exit'


def test_root_moves_wrap_and_clear_notice_for_a1_and_e4():
    m = HostMenuModel()
    assert m.move(1) == 1 and m.current_item()['id'] == 'card'
    assert m.move(1) == 2 and m.current_item()['id'] == 'capture'
    assert m.move(-2) == 0 and m.move(-1) == 6 and m.current_item()['id'] == 'pixel_shift'
    assert m.move(1) == 0, '7 项循环'
    m.notice = 'x'; m.move(-1)
    assert m.root_index == 6 and m.notice == ''
    e4 = HostMenuModel(tab='E4')
    assert e4.move(-1) == 5 and e4.current_item()['label'] == 'Reset Custom Functions'
    assert e4.move(1) == 0 and e4.current_item()['label'] == '22. Save Rotation Info'


def test_submenu_adjust_links_three_host_params_and_raw_is_example_only():
    hp = HostParams()
    m = HostMenuModel(tab='A1', root_index=2)
    assert m.adjust(hp, 1) is False and hp.value('format') == 'RAW', 'root 不调值'
    assert m.enter() == 'submenu'
    # File Format: RAW -> JPEG
    assert m.adjust(hp, 1) is True and hp.value('format') == 'JPEG'
    assert m.notice == 'File Format: JPEG'
    # JPEG Recorded Pixels: 24M -> 14M；根页 capture 同步显示 JPEG 14M
    m.move(1)
    assert m.adjust(hp, 1) is True and hp.value('jpeg_pixels') == '14M'
    assert m.notice == 'JPEG Recorded Pixels: 14M'
    assert root_values(hp)['capture'] == 'JPEG 14M'
    # JPEG Quality: BEST -> BETTER（4WL=-1 回 BEST）
    m.move(1)
    assert m.adjust(hp, 1) is True and hp.value('jpeg_quality') == 'BETTER'
    assert m.adjust(hp, -1) is True and hp.value('jpeg_quality') == 'BEST'
    assert submenu_values(hp) == ['JPEG', '14M', 'BEST', 'PEF']
    # RAW File Format：PEF 示例，不改 HostParams，仅提示
    m.move(1)
    before = submenu_values(hp)
    assert m.adjust(hp, 1) is False and m.notice == NOTICE_RAW_ONLY
    assert submenu_values(hp) == before
    # 子菜单 4 项循环；enter 确认回 root 并带提示；再次进入 sub_index 复位 0；回 root 后 adjust 不做任何事。
    assert m.enter() == 'confirm' and m.layer == ROOT_LAYER
    assert 'confirmed' in m.notice and 'RAW File Format' in m.notice
    assert m.adjust(hp, 1) is False and hp.value('format') == 'JPEG'
    assert m.enter() == 'submenu' and m.sub_index == 0 and m.notice == ''
    assert m.move(1) == 1 and m.move(1) == 2 and m.move(1) == 3 and m.move(1) == 0
    assert m.back() == 'root' and m.notice == ''


def test_readonly_catalog_never_claims_host_param_changes():
    hp = HostParams(); before = hp.status_values()
    for code in MENU_TAB_ORDER:
        m = HostMenuModel(tab=code)
        for i in range(len(m.root_items())):
            m.root_index = i
            res = m.enter()
            if res == 'detail':
                assert m.adjust(hp, 1) is False and m.notice == NOTICE_READ_ONLY_MOVE
                assert m.enter() == 'readonly' and m.notice == NOTICE_READ_ONLY_CHILD
                m.back()
            elif res == 'notice':
                assert m.adjust(hp, 1) is False
            else:
                assert res == 'submenu' and code == 'A1' and m.root_items()[i]['id'] == 'capture'
                m.back()
    assert hp.status_values() == before and hp.changed_keys() == ()
