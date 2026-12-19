# -*- coding: utf-8 -*-
"""v35.0 Phase C1：宿主视口纯逻辑（viewport.py）+ Win32 工作区/DPI 诊断 + `run_ui --ui-info`。

reviewer-v35-c1 修复后：chrome 宽 16 计入 full/fit；clamp 边界；参数严格校验；来源字段；
包 __init__ 惰性导出使 --ui-info 不加载 unicorn/Tk/PIL；空 --sim-workarea= 退出 2。
"""

import ast
import json
import math
import os
import pathlib
import subprocess
import sys

import pytest

from k3ii.ui import viewport as V


def test_viewport_pure_classification_boundaries_with_chrome_width():
    assert V.VIEWPORT_SCHEMA == 'ui-viewport-v1'
    assert V.DESIGN_MAIN == (1034, 1293) and V.MAIN_CHROME == (16, 40) and V.VIEW_MARGIN == 8
    # full 边界：宽 ≥ 1034+16+2×8=1066，且高 ≥ 1293+40+2×8=1349（窗框宽 16 必须计入）。
    assert V.classify_viewport((0, 0, 1066, 1349)) == V.VIEW_FULL
    assert V.classify_viewport((0, 0, 1065, 1349)) == V.VIEW_COMPACT
    assert V.classify_viewport((0, 0, 1066, 1348)) == V.VIEW_COMPACT
    assert V.classify_viewport((0, 0, 1050, 1349)) == V.VIEW_COMPACT, '1050 宽只够客户区+留白，不够窗框 16'
    assert V.classify_viewport((0, 0, 2560, 1392)) == V.VIEW_FULL
    assert V.classify_viewport((0, 0, 2560, 1440)) == V.VIEW_FULL
    assert V.classify_viewport((0, 0, 1920, 1080)) == V.VIEW_COMPACT
    assert V.classify_viewport((0, 0, 1366, 728)) == V.VIEW_COMPACT
    assert V.classify_viewport((100, 50, 1066, 1349)) == V.VIEW_FULL
    assert V.classify_viewport((2560, 1392)) == V.VIEW_FULL
    # 自定义 chrome / margin：宽度也参与；错误类型/负值统一 ValueError。
    assert V.classify_viewport((0, 0, 1034, 1293), chrome=(0, 0), margin=0) == V.VIEW_FULL
    assert V.classify_viewport((0, 0, 1049, 1293), chrome=(16, 0), margin=0) == V.VIEW_COMPACT
    for kwargs in (dict(chrome=0), dict(chrome=(16,)), dict(chrome=(16, -1)), dict(chrome=(16, 1.5)),
                   dict(margin=-1), dict(margin=True), dict(margin=1.5)):
        with pytest.raises(ValueError):
            V.classify_viewport((0, 0, 2560, 1440), **kwargs)
    with pytest.raises(ValueError):
        V.classify_viewport((0, 0, 0, 100))


def test_fit_main_size_scenarios_and_bounds_include_chrome_width():
    assert V.fit_main_size((0, 0, 2560, 1392)) == (1034, 1293)   # 本机工作区：设计主窗不变
    assert V.fit_main_size((0, 0, 2560, 1440)) == (1034, 1293)
    assert V.fit_main_size((0, 0, 1920, 1080)) == (1034, 1024)
    assert V.fit_main_size((0, 0, 1366, 728)) == (1034, 672)
    assert V.fit_main_size((0, 0, 1280, 720)) == (1034, 664)
    assert V.fit_main_size((0, 0, 1024, 768)) == (992, 712), '宽 max=1024-16-16=992'
    assert V.fit_main_size((0, 0, 800, 600)) == (768, 544), '宽 max=800-16-16=768'
    assert V.fit_main_size((0, 0, 320, 240)) == (288, 184)
    assert V.fit_main_size((0, 0, 1050, 1349)) == (1018, 1293), '宽 1050-16-16=1018；高 1349-40-16=1293'
    for work in ((1920, 1080), (1366, 728), (1280, 720), (1024, 768), (800, 600), (640, 480), (320, 240)):
        w, h = V.fit_main_size(work)
        assert 1 <= w <= V.DESIGN_MAIN[0] and 1 <= h <= V.DESIGN_MAIN[1]
        assert w + V.MAIN_CHROME[0] + 2 * V.VIEW_MARGIN <= work[0]
        assert h + V.MAIN_CHROME[1] + 2 * V.VIEW_MARGIN <= work[1]
    assert V.fit_main_size((0, 0, 20, 20)) == (1, 1), '极小工作区不产生 0/负尺寸'


def test_resolve_ui_scale_auto_explicit_rounding_and_invalid():
    assert V.resolve_ui_scale('auto', 1.0) == 1.0
    assert V.resolve_ui_scale(None, 1.25) == 1.25 and V.resolve_ui_scale('AUTO', 1.5) == 1.5
    assert V.resolve_ui_scale('', 1.5) == 1.5
    assert V.resolve_ui_scale('auto', 0.5) == V.UI_SCALE_MIN == 0.75
    assert V.resolve_ui_scale('auto', 3.0) == V.UI_SCALE_MAX == 2.0
    assert V.resolve_ui_scale('auto', float('nan')) == 1.0
    for v in ('0.75', '1', 1.25, 1.5, 2.0):
        assert V.resolve_ui_scale(v, 1.0) == float(v)
    assert V.resolve_ui_scale(1.005, 1.0) == 1.0, '显式值 round 到 2 位（docstring 明示）'
    for bad in ('0.74', '2.01', 0, -1, 'abc', float('nan'), float('inf')):
        with pytest.raises(ValueError):
            V.resolve_ui_scale(bad, 1.0)


def test_parse_sim_workarea_and_normalize_strict_validation():
    assert V.parse_sim_workarea('1366x728') == (0, 0, 1366, 728)
    assert V.parse_sim_workarea(' 1280X720 ') == (0, 0, 1280, 720)
    assert V.parse_sim_workarea('1920×1080') == (0, 0, 1920, 1080)
    for bad in ('bad', '0x720', '1366x', '1366x239', '320x0', '1x2x3', '', '1_366x728', '+1366x728'):
        with pytest.raises(ValueError):
            V.parse_sim_workarea(bad)
    assert V.normalize_work_area((1366, 728)) == (0, 0, 1366, 728)
    assert V.normalize_work_area((10, 20, 1366, 728)) == (10, 20, 1366, 728)
    assert V.normalize_work_area([0, 0, '1280', '720']) == (0, 0, 1280, 720)
    # 顶层字符串/bytes/映射/bool/NaN/非整 float 一律拒绝；None/坏长度/非正尺寸拒绝。
    from types import MappingProxyType
    for bad in ((0, 0), (0, 0, 100), (0, 0, -5, 100), 'bad', None, (0, 0, 100, 0),
                '1234', '88', {1: 2, 3: 4, 5: 6, 7: 8}, b'1234', (True, 100), (0, 0, True, 100),
                (0, 0, True, True), (0, 0, 100.5, 200), (0, 0, float('nan'), 200),
                {1, 2, 3, 4}, frozenset({1, 2, 3, 4}), MappingProxyType({1: 2, 3: 4}),
                (0, 0, float('inf'), 200), (0, 0, '1e2', 200)):
        with pytest.raises(ValueError):
            V.normalize_work_area(bad)


def test_clamp_point_and_positions_respect_work_area_edges():
    work = (0, 0, 1366, 728)
    assert V.clamp_point(20, 30, 515, 440, work) == (20, 30), '已在工作区内不改位置'
    assert V.clamp_point(-100, -50, 515, 440, work) == (8, 8)
    assert V.clamp_point(9999, 9999, 515, 440, work) == (1366 - 8 - 515, 728 - 8 - 440)
    # 窗口大于工作区：无法全放下 → 贴左/上缘 (0/left)，右/下溢出明确保留，不假装放得下。
    assert V.clamp_point(9999, 0, 2000, 900, work) == (0, 0)
    # clamp 边界：能放入工作区但放不下双留白时，该轴收缩有效留白，仍保证整窗在工作区内。
    assert V.clamp_point(-100, -50, 1359, 700, work) == (3, 8)
    x, y = V.clamp_point(9999, 9999, 1359, 700, work)
    assert x + 1359 <= 1366 and y + 700 <= 728 and x >= 0 and y >= 0
    assert V.clamp_point(-100, -50, 1366, 728, work) == (0, 0)
    x, y = V.clamp_point(-100, -50, 500, 725, work)
    assert x == 8 and y == 1 and y + 725 == 726 <= 728, '高度 725：有效留白收缩到 1'
    assert V.clamp_point(-100, -50, 500, 728, work) == (8, 0)
    # 只有真超过工作区尺寸才允许溢出：右/下缘保留越界事实。
    xo, yo = V.clamp_point(-100, -50, 1367, 729, work)
    assert (xo, yo) == (0, 0) and xo + 1367 > 1366 and yo + 729 > 728
    # 偏移工作区（如任务栏在左/上）：仍夹到 left/top 内。
    off = (100, 50, 1400, 800)
    assert V.clamp_point(-500, -500, 515, 440, off) == (108, 58)
    assert V.clamp_point(5000, 5000, 515, 440, off) == (100 + 1400 - 8 - 515, 50 + 800 - 8 - 440)
    x, y = V.clamp_point(-500, -500, 1395, 800, off)
    assert x + 1395 <= 1500 and x >= 100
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
    assert V.work_area_for_root(fake) == (0, 0, 1366, 728), 'fake root 无 tk → 回退整屏'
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
    for key in ('schema', 'platform', 'screen', 'screen_source', 'work_area', 'work_area_source',
                'dpi_ratio', 'ui_scale', 'ui_scale_effective', 'design_main', 'chrome', 'margin',
                'viewport_class', 'fit_main', 'simulated'):
        assert key in info
    assert info['schema'] == V.VIEWPORT_SCHEMA and info['simulated'] is False
    assert info['ui_scale'] == 'auto' and info['screen_source'] in ('win32', 'fallback')
    assert info['work_area_source'] in ('win32', 'fallback')
    # 不写死 96DPI=1.0：用关系式校验（HiDPI 主机也稳），同时范围合理。
    assert 0.5 <= info['dpi_ratio'] <= 4.0
    assert info['ui_scale_effective'] == V.resolve_ui_scale('auto', info['dpi_ratio'])
    assert info['screen'] == list(V.get_screen_size())
    assert info['work_area'] == list(V.get_work_area(tuple(info['screen'])))
    assert info['viewport_class'] in (V.VIEW_FULL, V.VIEW_COMPACT)
    assert info['fit_main'] == list(V.fit_main_size(tuple(info['work_area'])))
    sim = V.viewport_info(simulated_workarea=(1366, 728))
    assert sim['simulated'] is True and sim['work_area'] == [0, 0, 1366, 728]
    assert sim['work_area_source'] == 'simulated' and sim['screen_source'] == info['screen_source']
    assert sim['viewport_class'] == V.VIEW_COMPACT and sim['fit_main'] == [1034, 672]
    assert sim['screen'] == info['screen'], '模拟只覆盖工作区，不伪造真实屏幕尺寸'
    assert sim['ui_scale_effective'] == V.resolve_ui_scale('auto', sim['dpi_ratio'])
    # 显式 fake root：screen 1366×728（无 tk →整屏工作区+source=screen_fallback），winfo_fpixels=120→dpi1.25。
    class _Root:
        def winfo_screenwidth(self): return 1366
        def winfo_screenheight(self): return 728
        def winfo_fpixels(self, s): return 120.0
    r = V.viewport_info(root=_Root())
    assert r['simulated'] is False and r['screen'] == [1366, 728] and r['work_area'] == [0, 0, 1366, 728]
    assert r['screen_source'] == 'root' and r['work_area_source'] == 'screen_fallback'
    assert r['dpi_ratio'] == 1.25 and r['ui_scale_effective'] == 1.25 and r['viewport_class'] == V.VIEW_COMPACT
    # override 来源字段；显式 ui_scale 体现在 effective；非法报错。
    class _Root2(_Root):
        work_area_override = (0, 0, 1400, 1400)
    r2 = V.viewport_info(root=_Root2())
    assert r2['work_area_source'] == 'root_override' and r2['work_area'] == [0, 0, 1400, 1400]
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
    assert mods <= {'collections', 'ctypes', 'math', 'os', 'sys'}, mods
    assert not ({'tkinter', 'unicorn', 'PIL', 'k3ii'} & mods)
    assert 'SPI_GETWORKAREA' in text and 'GetDpiForSystem' in text and 'simulated' in text


def test_package_lazy_exports_decouple_viewport_from_engine_and_keep_old_imports():
    root = pathlib.Path(__file__).resolve().parents[1]
    py = sys.executable
    env = dict(os.environ); env['PYTHONPATH'] = str(root) + os.pathsep + env.get('PYTHONPATH', '')
    probe = ("import sys; from k3ii.ui import viewport; "
             "print('AFTER_VIEWPORT', {k: (k in sys.modules) for k in ['tkinter','PIL','unicorn','k3ii.ui.session','k3ii.ui.input','k3ii.ui.app']}); "
             "from k3ii.ui import EmulatorSession, SessionError; "
             "print('AFTER_IMPORT', EmulatorSession.__name__, SessionError.__name__, 'unicorn' in sys.modules)")
    p = subprocess.run([py, '-c', probe], cwd=str(root), env=env, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=30)
    assert p.returncode == 0, p.stderr[-500:]
    lines = p.stdout.strip().splitlines()
    assert lines[0].startswith('AFTER_VIEWPORT')
    mods = ast.literal_eval(lines[0].split(' ', 1)[1])
    assert mods == {'tkinter': False, 'PIL': False, 'unicorn': False, 'k3ii.ui.session': False,
                    'k3ii.ui.input': False, 'k3ii.ui.app': False}, mods
    assert lines[1].startswith('AFTER_IMPORT EmulatorSession SessionError'), lines[1]


def test_run_ui_ui_info_cli_no_assets_no_engine_and_errors(tmp_path):
    root = pathlib.Path(__file__).resolve().parents[1]
    py = sys.executable
    env = dict(os.environ); env['PYTHONPATH'] = str(root) + os.pathsep + env.get('PYTHONPATH', '')
    def run_cli(script_dir, *args):
        return subprocess.run([py, '-B', '-u', 'run_ui.py'] + list(args), cwd=str(script_dir), env=env,
                              capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
    # 1) 拷贝到无镜像/无检查点/无 _analysis 的临时目录运行 --ui-info：仍须 rc0（证明不依赖资产/不启动）。
    copy_dir = tmp_path / 'isolated_runner'
    copy_dir.mkdir()
    (copy_dir / 'run_ui.py').write_text((root / 'run_ui.py').read_text(encoding='utf-8'), encoding='utf-8')
    p = run_cli(copy_dir, '--ui-info', '--sim-workarea', '1366x728')
    assert p.returncode == 0, p.stderr[-500:]
    info = json.loads(p.stdout)
    assert info['schema'] == 'ui-viewport-v1' and info['simulated'] is True
    assert info['work_area'] == [0, 0, 1366, 728] and info['viewport_class'] == 'compact'
    assert info['fit_main'] == [1034, 672] and info['work_area_source'] == 'simulated'
    assert info['ui_scale_effective'] == V.resolve_ui_scale('auto', info['dpi_ratio'])
    assert not (copy_dir / '_analysis').exists() and not (copy_dir / '_checkpoints').exists()
    # 2) 本机真实诊断：no simulated；范围/关系式断言，不写死 96DPI。
    p0 = run_cli(root, '--ui-info')
    assert p0.returncode == 0, p0.stderr[-500:]
    i0 = json.loads(p0.stdout)
    assert i0['simulated'] is False and i0['schema'] == 'ui-viewport-v1'
    assert i0['design_main'] == [1034, 1293] and i0['work_area'][2] > 0 and i0['work_area'][3] > 0
    assert i0['fit_main'][0] <= 1034 and i0['fit_main'][1] <= 1293
    assert 0.5 <= i0['dpi_ratio'] <= 4.0 and i0['ui_scale_effective'] == V.resolve_ui_scale('auto', i0['dpi_ratio'])
    # 3) 空/非法 sim 与孤立参数：一律 rc2，不得落入正常启动（不建窗/不碰资产），不静默当真。
    for args in (('--ui-info', '--sim-workarea', 'bad'), ('--ui-info', '--sim-workarea='),
                 ('--sim-workarea', '1366x728'), ('--sim-workarea=')):
        bad = run_cli(root, *args)
        assert bad.returncode == 2, (args, bad.returncode, bad.stdout[-200:], bad.stderr[-200:])
    assert '参数错误' in run_cli(root, '--ui-info', '--sim-workarea=').stdout
    assert '仅用于 --ui-info' in run_cli(root, '--sim-workarea=').stdout
    # 4) 子进程 sys.modules / 文件审计：--ui-info 不加载 Tk/PIL/unicorn/session/TkApp，不读镜像/检查点。
    audit_code = "\n".join([
        "import io, json, sys, contextlib",
        "sys.path.insert(0, %r)" % str(root),
        "import run_ui",
        "opened = []",
        "def _hook(ev, args):",
        "    if ev == 'open' and isinstance(args[0], str) and not args[0].endswith(('.py', '.pyc', '.pyd', '.dll')):",
        "        opened.append(str(args[0]))",
        "sys.addaudithook(_hook)",
        "buf = io.StringIO()",
        "with contextlib.redirect_stdout(buf):",
        "    rc = run_ui.main(['--ui-info', '--sim-workarea', '1366x728'])",
        "json.dump({'rc': rc, 'mods': {k: k in sys.modules for k in ['tkinter', 'PIL', 'unicorn', 'k3ii.ui.session', 'k3ii.ui.input', 'k3ii.ui.app', 'k3ii.ui.viewport']}, 'opened': opened}, sys.stdout)",
        "sys.stdout.write('\\n__AUDIT_END__\\n')",
    ])
    pa = subprocess.run([py, '-B', '-c', audit_code], cwd=str(root), env=env, capture_output=True, text=True,
                        encoding='utf-8', errors='replace', timeout=30)
    assert pa.returncode == 0, pa.stderr[-800:]
    raw = pa.stdout.split('__AUDIT_END__')[0].strip()
    audit = json.loads(raw)
    assert audit['rc'] == 0, audit
    assert audit['mods'] == {'tkinter': False, 'PIL': False, 'unicorn': False, 'k3ii.ui.session': False,
                             'k3ii.ui.input': False, 'k3ii.ui.app': False, 'k3ii.ui.viewport': True}, audit['mods']
    joined = '\n'.join(audit['opened'])
    assert 'p0_image.bin' not in joined and 'boot.k3s' not in joined and 'frame_' not in joined, audit['opened'][:5]
    # 5) 静态接线/帮助文案（--help 不启动窗口）。
    text = (root / 'run_ui.py').read_text(encoding='utf-8')
    assert '--ui-info' in text and '--sim-workarea' in text and 'viewport_info' in text
    h = run_cli(root, '--help')
    assert h.returncode == 0 and '--ui-info' in h.stdout and '--sim-workarea' in h.stdout
