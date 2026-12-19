# -*- coding: utf-8 -*-
"""v35.0 Phase C C1：宿主视口纯逻辑（viewport.py）+ Win32 工作区/DPI 诊断 + `run_ui --ui-info`。"""

import ast
import json
import math
import pathlib
import subprocess
import sys

import pytest

from k3ii.ui import viewport as V


def test_viewport_pure_classification_boundaries():
    assert V.VIEWPORT_SCHEMA == 'ui-viewport-v1'
    assert V.DESIGN_MAIN == (1034, 1293) and V.MAIN_CHROME == (16, 40) and V.VIEW_MARGIN == 8
    # full 边界：宽 ≥ 1034+2×8=1050，且高 ≥ 1293+40+2×8=1349。
    assert V.classify_viewport((0, 0, 1050, 1349)) == V.VIEW_FULL
    assert V.classify_viewport((0, 0, 1049, 1349)) == V.VIEW_COMPACT
    assert V.classify_viewport((0, 0, 1050, 1348)) == V.VIEW_COMPACT
    assert V.classify_viewport((0, 0, 2560, 1392)) == V.VIEW_FULL
    assert V.classify_viewport((0, 0, 2560, 1440)) == V.VIEW_FULL
    assert V.classify_viewport((0, 0, 1920, 1080)) == V.VIEW_COMPACT
    assert V.classify_viewport((0, 0, 1366, 728)) == V.VIEW_COMPACT
    # 非零 origin：只按宽高判断。
    assert V.classify_viewport((100, 50, 1050, 1349)) == V.VIEW_FULL
    # (w,h) 形式归一为 (0,0,w,h)。
    assert V.classify_viewport((2560, 1392)) == V.VIEW_FULL
    with pytest.raises(ValueError):
        V.classify_viewport((0, 0, 0, 100))
    with pytest.raises(ValueError):
        V.classify_viewport((0, 0, 100, -1))


def test_fit_main_size_scenarios_and_bounds():
    assert V.fit_main_size((0, 0, 2560, 1392)) == (1034, 1293)   # 100% 本机工作区：主窗不变
    assert V.fit_main_size((0, 0, 2560, 1440)) == (1034, 1293)
    assert V.fit_main_size((0, 0, 1920, 1080)) == (1034, 1024)   # max_h=1080-40-16
    assert V.fit_main_size((0, 0, 1366, 728)) == (1034, 672)
    assert V.fit_main_size((0, 0, 1280, 720)) == (1034, 664)
    assert V.fit_main_size((0, 0, 1024, 768)) == (1008, 712)
    assert V.fit_main_size((0, 0, 800, 600)) == (784, 544)
    for work in ((1920, 1080), (1366, 728), (1280, 720), (1024, 768), (800, 600), (640, 480)):
        w, h = V.fit_main_size(work)
        assert 1 <= w <= V.DESIGN_MAIN[0] and 1 <= h <= V.DESIGN_MAIN[1]
        assert w + 2 * V.VIEW_MARGIN <= work[0] or w == work[0] - 2 * V.VIEW_MARGIN
        assert h + V.MAIN_CHROME[1] + 2 * V.VIEW_MARGIN <= work[1]
    # 极小工作区不产生 0/负尺寸（向下贴边/最小 1px），由上层 compact 决策兜底。
    assert V.fit_main_size((0, 0, 20, 20)) == (4, 1)


def test_resolve_ui_scale_auto_explicit_and_invalid():
    assert V.resolve_ui_scale('auto', 1.0) == 1.0
    assert V.resolve_ui_scale(None, 1.25) == 1.25 and V.resolve_ui_scale('AUTO', 1.5) == 1.5
    assert V.resolve_ui_scale('', 1.5) == 1.5
    assert V.resolve_ui_scale('auto', 0.5) == V.UI_SCALE_MIN == 0.75
    assert V.resolve_ui_scale('auto', 3.0) == V.UI_SCALE_MAX == 2.0
    assert V.resolve_ui_scale('auto', float('nan')) == 1.0
    for v in ('0.75', '1', 1.25, 1.5, 2.0):
        assert V.resolve_ui_scale(v, 1.0) == float(v)
    for bad in ('0.74', '2.01', 0, -1, 'abc', float('nan'), float('inf')):
        with pytest.raises(ValueError):
            V.resolve_ui_scale(bad, 1.0)


def test_parse_sim_workarea_and_normalize_work_area():
    assert V.parse_sim_workarea('1366x728') == (0, 0, 1366, 728)
    assert V.parse_sim_workarea(' 1280X720 ') == (0, 0, 1280, 720)
    assert V.parse_sim_workarea('1920×1080') == (0, 0, 1920, 1080)
    for bad in ('bad', '0x720', '1366x', '1366x239', '320x0', '1x2x3'):
        with pytest.raises(ValueError):
            V.parse_sim_workarea(bad)
    assert V.normalize_work_area((1366, 728)) == (0, 0, 1366, 728)
    assert V.normalize_work_area((10, 20, 1366, 728)) == (10, 20, 1366, 728)
    assert V.normalize_work_area([0, 0, '1280', '720']) == (0, 0, 1280, 720)
    for bad in ((0, 0), (0, 0, 100), (0, 0, -5, 100), 'bad', None, (0, 0, 100, 0)):
        with pytest.raises(ValueError):
            V.normalize_work_area(bad)


def test_clamp_point_and_positions_respect_work_area():
    work = (0, 0, 1366, 728)
    assert V.clamp_point(20, 30, 515, 440, work) == (20, 30), '已在工作区内不改位置'
    assert V.clamp_point(-100, -50, 515, 440, work) == (8, 8)
    assert V.clamp_point(9999, 9999, 515, 440, work) == (1366 - 8 - 515, 728 - 8 - 440)
    assert V.clamp_point(9999, 0, 2000, 900, work) == (8, 8), '大于工作区的窗口贴左上留白（不假装全放得下）'
    # 带偏移工作区（如副屏/任务栏在左）：也夹到 left/top 留白内。
    off = (100, 50, 1400, 800)
    assert V.clamp_point(-500, -500, 515, 440, off) == (108, 58)
    assert V.clamp_point(5000, 5000, 515, 440, off) == (100 + 1400 - 8 - 515, 50 + 800 - 8 - 440)
    positions = {'float': (-100, 20), 'body': (2000, 900), 'controls': (600, 300), 'ghost': (1, 1)}
    sizes = {'float': (515, 440), 'body': (790, 320), 'controls': (587, 658)}
    out = V.clamp_positions(positions, sizes, work)
    assert out == {'float': (8, 20), 'body': (1366 - 8 - 790, 728 - 8 - 320), 'controls': (600, 728 - 8 - 658)}
    out2 = V.clamp_positions({'float': (-100, 20)}, [('float', 515, 440)], work, margin=4)
    assert out2 == {'float': (4, 20)}
    assert V.clamp_positions({'ghost': (1, 1)}, sizes, work) == {}


def test_work_area_for_root_override_fake_fallback_and_host_probe():
    class _Fake:
        def winfo_screenwidth(self): return 1366
        def winfo_screenheight(self): return 728
    fake = _Fake()
    assert V.work_area_for_root(fake) == (0, 0, 1366, 728), 'fake root 无 tk → 回退整屏（旧测试几何不变）'
    fake.work_area_override = (0, 0, 1366, 720)
    assert V.work_area_for_root(fake) == (0, 0, 1366, 720)
    del fake.work_area_override
    fake.work_area = (0, 0, 1280, 700)
    assert V.work_area_for_root(fake) == (0, 0, 1280, 700)
    # 真实宿主只读探针（不建窗）：尺寸合理；工作区不超出主屏；DPI 在合理范围。
    sw, sh = V.get_screen_size()
    assert sw >= 800 and sh >= 600
    wl, wt, ww, wh = V.get_work_area((sw, sh))
    assert wl >= 0 and wt >= 0 and ww > 0 and wh > 0
    assert wl + ww <= sw + 1 and wt + wh <= sh + 1
    dpi = V.get_dpi_ratio()
    assert math.isfinite(dpi) and 0.5 <= dpi <= 4.0


def test_viewport_info_host_simulated_and_root_paths():
    info = V.viewport_info()
    for key in ('schema', 'platform', 'screen', 'work_area', 'dpi_ratio', 'ui_scale', 'ui_scale_effective',
                'design_main', 'chrome', 'margin', 'viewport_class', 'fit_main', 'simulated'):
        assert key in info
    assert info['schema'] == V.VIEWPORT_SCHEMA and info['simulated'] is False
    assert info['ui_scale'] == 'auto' and info['ui_scale_effective'] == 1.0 and info['dpi_ratio'] == 1.0
    assert info['screen'] == list(V.get_screen_size())
    assert info['work_area'] == list(V.get_work_area(tuple(info['screen'])))
    assert info['viewport_class'] in (V.VIEW_FULL, V.VIEW_COMPACT)
    assert info['fit_main'] == list(V.fit_main_size(tuple(info['work_area'])))
    sim = V.viewport_info(simulated_workarea=(1366, 728))
    assert sim['simulated'] is True and sim['work_area'] == [0, 0, 1366, 728]
    assert sim['viewport_class'] == V.VIEW_COMPACT and sim['fit_main'] == [1034, 672]
    assert sim['screen'] == info['screen'], '模拟只覆盖工作区，不伪造真实屏幕尺寸'
    # 显式 fake root：screen 1366×728（无 tk →整屏工作区），winfo_fpixels=120→dpi1.25→auto scale 1.25。
    class _Root:
        def winfo_screenwidth(self): return 1366
        def winfo_screenheight(self): return 728
        def winfo_fpixels(self, s): return 120.0
    r = V.viewport_info(root=_Root())
    assert r['simulated'] is False and r['screen'] == [1366, 728] and r['work_area'] == [0, 0, 1366, 728]
    assert r['dpi_ratio'] == 1.25 and r['ui_scale_effective'] == 1.25 and r['viewport_class'] == V.VIEW_COMPACT
    # 显式 ui_scale 在 info 里体现 effective；非法报错。
    assert V.viewport_info(ui_scale='1.5')['ui_scale_effective'] == 1.5
    with pytest.raises(ValueError):
        V.viewport_info(ui_scale='9')


def test_viewport_module_has_no_tk_or_firmware_imports():
    src = pathlib.Path(__file__).resolve().parents[1] / 'k3ii' / 'ui' / 'viewport.py'
    text = src.read_text(encoding='utf-8')
    mods = set()
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Import):
            mods.update(a.name.split('.')[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            mods.add((node.module or '').split('.')[0])
    assert mods <= {'ctypes', 'math', 'os', 'sys'}, mods
    assert not ({'tkinter', 'unicorn', 'PIL', 'k3ii'} & mods)
    assert 'SPI_GETWORKAREA' in text and 'GetDpiForSystem' in text and 'simulated' in text


def test_run_ui_ui_info_cli_golden_simulated_and_errors():
    root = pathlib.Path(__file__).resolve().parents[1]
    py = sys.executable
    def run(*args):
        return subprocess.run([py, '-u', 'run_ui.py'] + list(args), cwd=str(root),
                              capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
    # 模拟 1366×728：无需镜像/检查点（在设备启动前返回）；输出 JSON 且 simulated:true。
    p = run('--ui-info', '--sim-workarea', '1366x728')
    assert p.returncode == 0, p.stderr[-500:]
    info = json.loads(p.stdout)
    assert info['schema'] == 'ui-viewport-v1' and info['simulated'] is True
    assert info['work_area'] == [0, 0, 1366, 728] and info['viewport_class'] == 'compact'
    assert info['fit_main'] == [1034, 672] and info['ui_scale'] == 'auto' and info['ui_scale_effective'] == 1.0
    # 本机真实诊断：不模拟，工作区与主屏/设计值合法；退出 0（不建窗/不碰固件）。
    p0 = run('--ui-info')
    assert p0.returncode == 0, p0.stderr[-500:]
    i0 = json.loads(p0.stdout)
    assert i0['simulated'] is False and i0['schema'] == 'ui-viewport-v1'
    assert i0['design_main'] == [1034, 1293] and i0['work_area'][2] > 0 and i0['work_area'][3] > 0
    assert i0['fit_main'][0] <= 1034 and i0['fit_main'][1] <= 1293
    # 非法模拟值/孤立 --sim-workarea：明确 exit 2，不静默忽略。
    bad = run('--ui-info', '--sim-workarea', 'bad')
    assert bad.returncode == 2 and '参数错误' in bad.stdout + bad.stderr
    orphan = run('--sim-workarea', '1366x728')
    assert orphan.returncode == 2 and '仅用于 --ui-info' in orphan.stdout + orphan.stderr
    # 静态接线/帮助文案（--help 不启动任何窗口）。
    text = (root / 'run_ui.py').read_text(encoding='utf-8')
    assert '--ui-info' in text and '--sim-workarea' in text and 'viewport_info' in text
    h = run('--help')
    assert h.returncode == 0 and '--ui-info' in h.stdout and '--sim-workarea' in h.stdout
