# -*- coding: utf-8 -*-
"""v35.0 Phase C2：响应式主窗纯计划 + hidden Tk 实测（full/compact/scale/scroll）+ 新 CLI 选项。"""

import json
import os
import pathlib
import subprocess
import sys

import pytest

from k3ii.ui import viewport as V

REPO = str(pathlib.Path(__file__).resolve().parents[1])
PROBE_SRC = r'''# -*- coding: utf-8 -*-
import sys, os, json, time, pathlib, tempfile, tkinter as tk
REPO = os.environ['C2_REPO']
sys.path.insert(0, REPO)
_OrigTk = tk.Tk
class _HiddenTk(_OrigTk):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self.attributes('-alpha', 0.0)   # 已映射但全透明：真实视口尺寸/滚动可测（reviewer M2）
tk.Tk = _HiddenTk
from k3ii.ui import realscreen as R
from k3ii.ui.app import TkApp
from k3ii.ui.keylabels import REALSCREEN_KEY_ORDER
class S:
    boot_kind = 'stub'
    def state(self): return {'boot':'stub','ins':0,'tick':123,'fw_tick':0,'stop':'-','frames':0,'keys':'clean'}
    def close(self): pass
class Br:
    dirty = False
    def ensure_clean(self): return {'recovered': False}
    def tap_matrix(self, name): return {'name':name,'group':0,'bit':0,'mask':1,'down':{'press':1},'up':{'release':1}}
    def tap(self, name, mode): return {'name':name,'up_status':[0]*13,'down_bit':0,'up_bit':0}
cfg = json.loads(os.environ['C2_PROBE_CFG'])
tmp = pathlib.Path(tempfile.mkdtemp(prefix='c2probe_'))
src = R.RealStatusSource(tmp / 'frame.png')
app = TkApp(S(), Br(), src, auto_capture=False, screen_box=(480, 320), key_box=(640, 132),
            key_order=REALSCREEN_KEY_ORDER, poll_ms=60000, main_size=(1034, 1293),
            ui_scale=cfg.get('ui_scale', 'auto'), sim_workarea=tuple(cfg['sim']) if cfg.get('sim') else None)
app.root.update_idletasks(); app.root.update(); time.sleep(0.45); app.root.update(); app.root.update_idletasks()
res = {'compact': app._compact_mode, 'size': list(app._main_size), 'pos': list(app._main_pos or []),
       'geom': app.root.geometry(), 'actual': [app.root.winfo_width(), app.root.winfo_height()],
       'title': str(app.root.title()), 'parent_is_root': app._parent is app.root, 'scroll': app._scroll_canvas is not None,
       'scaling': float(app.root.tk.call('tk', 'scaling')), 'status': str(app.status.cget('text'))}
if app._scroll_canvas is not None:
    res.update({'canvas_wh': [app._scroll_canvas.winfo_width(), app._scroll_canvas.winfo_height()],
                'canvas_mapped': bool(app._scroll_canvas.winfo_ismapped()),
                'content_wh': [app._content.winfo_width(), app._content.winfo_height()],
                'content_mapped': bool(app._content.winfo_ismapped()),
                'content_item_w': float(app._scroll_canvas.itemcget(app._content_window, 'width')),
                'xview_top': [float(x) for x in app._scroll_canvas.xview()],
                'yview_top': [float(x) for x in app._scroll_canvas.yview()]})
def _st():
    reg = str(app._scroll_canvas.cget('scrollregion')).strip()
    vals = [float(x) for x in reg.split()] if reg else [0, 0, 0, 0]
    return {'region': vals, 'content_req': [app._content.winfo_reqwidth(), app._content.winfo_reqheight()],
            'xview': [float(x) for x in app._scroll_canvas.xview()], 'yview': [float(x) for x in app._scroll_canvas.yview()],
            'canvas_wh': [app._scroll_canvas.winfo_width(), app._scroll_canvas.winfo_height()],
            'content_wh': [app._content.winfo_width(), app._content.winfo_height()],
            'content_mapped': bool(app._content.winfo_ismapped()),
            'params_bottom': int(app.param_frame.winfo_y() + app.param_frame.winfo_height()),
            'help_req': [app.help_label.winfo_reqwidth(), app.help_label.winfo_reqheight()]}
if app._scroll_canvas is not None:
    res['before'] = _st()
    if cfg.get('open_menu'):
        app.screen.handle_key('KEY90'); cap = app.screen.capture(); app._on_capture(cap)
        app.root.update_idletasks(); app.root.update(); time.sleep(0.1); app.root.update()
        res['screen_page'] = app.screen.page; res['after_menu'] = _st()
    app._scroll_canvas.yview_moveto(1.0); app._scroll_canvas.xview_moveto(1.0); app.root.update_idletasks(); app.root.update()
    res['after_bottom'] = _st()
print('__C2JSON__' + json.dumps(res, ensure_ascii=False))
sys.stdout.flush(); os._exit(0)'''


def _run_probe(tmp_path, sim=None, ui_scale='auto', open_menu=False):
    tmp_path.mkdir(parents=True, exist_ok=True)
    script = tmp_path / 'c2_probe.py'
    script.write_text(PROBE_SRC, encoding='utf-8')
    env = dict(os.environ)
    env['C2_REPO'] = REPO
    env['C2_PROBE_CFG'] = json.dumps({'sim': list(sim) if sim else None, 'ui_scale': ui_scale, 'open_menu': bool(open_menu)})
    env['PYTHONPATH'] = REPO + os.pathsep + env.get('PYTHONPATH', '')
    env.setdefault('PYTHONUTF8', '1')
    p = subprocess.run([sys.executable, '-B', '-u', str(script)], cwd=REPO, env=env,
                       capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=40)
    assert p.returncode == 0, (p.returncode, p.stdout[-400:], p.stderr[-1500:])
    line = [ln for ln in p.stdout.splitlines() if ln.startswith('__C2JSON__')][-1]
    return json.loads(line[len('__C2JSON__'):])


def test_plan_responsive_pure_full_compact_scale():
    full = V.plan_responsive((0, 0, 2560, 1392))
    assert full['viewport_class'] == 'full' and full['compact'] is False
    assert full['fit_main'] == (1034, 1293) and full['outer_size'] == (1050, 1333)
    assert full['position'] == (8, 8) and full['apply_tk_scaling'] is False and full['effective_scale'] == 1.0
    c = V.plan_responsive((0, 0, 1366, 728))
    assert c['viewport_class'] == 'compact' and c['compact'] is True
    assert c['fit_main'] == (1034, 672) and c['outer_size'] == (1050, 712) and c['position'] == (158, 8)
    small = V.plan_responsive((0, 0, 1024, 768))
    assert small['fit_main'] == (992, 712) and small['outer_size'] == (1008, 752) and small['position'] == (8, 8)
    # 显式缩放：即使工作区够大也进 compact（滚动容纳放大字体），但保持左下左对齐不居中（把右侧留给独立面板）。
    s = V.plan_responsive((0, 0, 2560, 1392), ui_scale='1.25', dpi_ratio=1.0)
    assert s['viewport_class'] == 'full' and s['compact'] is True and s['apply_tk_scaling'] is True
    assert s['effective_scale'] == 1.25 and s['fit_main'] == (1034, 1293) and s['position'] == (8, 8)
    s2 = V.plan_responsive((0, 0, 1366, 728), ui_scale='1.5', dpi_ratio=1.0)
    assert s2['compact'] is True and s2['effective_scale'] == 1.5 and s2['position'] == (158, 8)
    # auto 跟随 dpi_ratio：1.25/1.5 触发缩放 compact；1.0 不触发。
    d = V.plan_responsive((0, 0, 2560, 1392), ui_scale='auto', dpi_ratio=1.25)
    assert d['effective_scale'] == 1.25 and d['apply_tk_scaling'] is True and d['compact'] is True
    assert V.plan_responsive((0, 0, 2560, 1392), ui_scale='auto', dpi_ratio=1.0)['compact'] is False
    # 位置+外框必须留在工作区留白内（常规工作区）。
    for work in ((2560, 1392), (1366, 728), (1024, 768), (800, 600)):
        p = V.plan_responsive(work)
        x, y = p['position']; ow, oh = p['outer_size']
        assert x >= 8 and y >= 8 and x + ow <= work[0] - 8 and y + oh <= work[1] - 8, (work, p)
    with pytest.raises(ValueError):
        V.plan_responsive((0, 0, 2560, 1392), ui_scale='9')
    with pytest.raises(ValueError):
        V.plan_responsive((0, 0, 0, 0))


def test_hidden_tk_full_is_unchanged_and_placed_within_workarea(tmp_path):
    r = _run_probe(tmp_path, sim=(0, 0, 2560, 1392), ui_scale='auto')
    assert r['compact'] is False and r['parent_is_root'] is True and r['scroll'] is False
    assert '模拟工作区 2560×1392' in r['title'], r['title']
    assert r['size'] == [1034, 1293] and r['pos'] == [8, 8]
    assert r['geom'].startswith('1034x1293+8+8'), r['geom']
    assert r['actual'] == [1034, 1293]
    assert abs(r['scaling'] - 96.0 / 72.0) < 0.01, r['scaling']
    assert '紧凑布局' not in r['status']


def test_hidden_tk_compact_scroll_reaches_menu_and_params(tmp_path):
    r = _run_probe(tmp_path, sim=(0, 0, 1366, 728), ui_scale='auto', open_menu=True)
    assert r['compact'] is True and r['parent_is_root'] is False and r['scroll'] is True
    assert '模拟工作区 1366×728' in r['title'], r['title']
    assert r['size'] == [1034, 672] and r['pos'] == [158, 8]
    assert r['geom'].startswith('1034x672+158+8'), r['geom']
    assert r['actual'] == [1034, 672]
    b = r['before']
    assert r['canvas_mapped'] is True and r['content_mapped'] is True
    assert r['canvas_wh'][0] >= 990 and r['canvas_wh'][1] >= 600, r['canvas_wh']
    assert r['content_wh'][0] >= r['canvas_wh'][0] - 2, (r['content_wh'], r['canvas_wh'])
    assert r['yview_top'][0] <= 0.001 and r['yview_top'][1] < 0.95, r['yview_top']
    assert b['content_req'][1] >= 1200 and b['region'][3] >= b['content_req'][1] - 2
    assert b['params_bottom'] <= b['content_req'][1] + 2
    assert r['after_bottom']['yview'][1] >= 0.999
    assert r['after_bottom']['content_wh'][1] <= r['after_bottom']['region'][3] + 2
    assert '紧凑布局' in r['status'] and '模拟工作区 1366×728' in r['status']
    # 打开菜单后内容（帮助/标题）变化，滚动区更新且仍可滚到底。
    am = r['after_menu']
    assert r['screen_page'] == 'menu'
    assert am['content_req'][1] >= 1250 and am['region'][3] >= am['content_req'][1] - 2
    assert am['params_bottom'] <= am['content_req'][1] + 2
    # 1024×768：客户区宽 992，高度 712；同一滚动宿主。
    r2 = _run_probe(tmp_path / 'small', sim=(0, 0, 1024, 768), ui_scale='auto')
    assert r2['compact'] is True and r2['size'] == [992, 712] and r2['pos'] == [8, 8]
    assert '模拟工作区 1024×768' in r2['title'], r2['title']
    assert r2['geom'].startswith('992x712+8+8') and r2['actual'] == [992, 712] and r2['scroll'] is True
    assert r2['canvas_mapped'] is True and r2['canvas_wh'][0] >= 950 and r2['canvas_wh'][1] >= 650, r2['canvas_wh']
    assert r2['yview_top'][1] < 0.99 and r2['after_bottom']['yview'][1] >= 0.999
    assert r2['before']['region'][3] >= r2['before']['content_req'][1] - 2


def test_hidden_tk_ui_scale_changes_scaling_and_keeps_content_scrollable(tmp_path):
    base = 96.0 / 72.0
    for scale, min_h in (('1.25', 1380), ('1.5', 1680)):
        r = _run_probe(tmp_path / ('s' + scale), sim=(0, 0, 1366, 728), ui_scale=scale, open_menu=False)
        eff = float(scale)
        assert r['compact'] is True and r['scroll'] is True and r['parent_is_root'] is False
        assert r['size'] == [1034, 672] and r['pos'] == [158, 8]
        assert r['geom'].startswith('1034x672+158+8')
        assert abs(r['scaling'] / base - eff) < 0.01, (scale, r['scaling'])
        b = r['before']
        assert r['canvas_mapped'] is True and r['content_mapped'] is True
        assert r['canvas_wh'][0] >= 990 and r['canvas_wh'][1] >= 600, r['canvas_wh']
        assert r['yview_top'][1] < 0.95, r['yview_top']
        if scale == '1.5':
            # 150%：内容宽 1218 > 可见 canvas (~1017) → 真实水平滚动必须存在且可滚到右端。
            assert r['content_wh'][0] > r['canvas_wh'][0] + 100, (r['content_wh'], r['canvas_wh'])
            assert r['xview_top'][1] < 0.90, r['xview_top']
        assert r['after_bottom']['xview'][1] >= 0.999, (scale, r['after_bottom']['xview'])
        assert b['content_req'][1] >= min_h, (scale, b['content_req'])
        assert b['region'][3] >= b['content_req'][1] - 2, (scale, b['region'], b['content_req'])
        assert b['params_bottom'] <= b['content_req'][1] + 2
        assert r['after_bottom']['yview'][1] >= 0.999, (scale, r['after_bottom']['yview'])
        assert ('UI 缩放 %sx' % ('1.25' if scale == '1.25' else '1.50')) in r['status'], r['status']
    # 工作区够大但显式缩放：窗口仍 1034×1293、左对齐 +8+8，内容走滚动宿主。
    r = _run_probe(tmp_path / 'bigscale', sim=(0, 0, 2560, 1392), ui_scale='1.25', open_menu=False)
    assert r['compact'] is True and r['scroll'] is True and r['parent_is_root'] is False
    assert r['size'] == [1034, 1293] and r['pos'] == [8, 8]
    assert r['geom'].startswith('1034x1293+8+8')
    b = r['before']
    assert r['canvas_mapped'] is True and r['content_mapped'] is True
    assert r['canvas_wh'][0] >= 990 and r['canvas_wh'][1] >= 1200, r['canvas_wh']
    assert r['yview_top'][1] < 0.95 and r['after_bottom']['yview'][1] >= 0.999
    assert r['after_bottom']['xview'][1] >= 0.999
    assert abs(r['scaling'] / base - 1.25) < 0.01
    assert b['content_req'][1] >= 1380 and b['region'][3] >= b['content_req'][1] - 2
    assert r['after_bottom']['yview'][1] >= 0.999


def test_c2_cli_ui_scale_and_sim_workarea_validation(tmp_path):
    py = sys.executable
    env = dict(os.environ); env['PYTHONPATH'] = REPO + os.pathsep + env.get('PYTHONPATH', '')
    env.setdefault('PYTHONUTF8', '1')
    def run(*args):
        return subprocess.run([py, '-B', '-u', 'run_ui.py'] + list(args), cwd=REPO, env=env,
                              capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
    p = run('--ui-info', '--ui-scale', '1.25', '--sim-workarea', '1366x728')
    assert p.returncode == 0, p.stderr[-500:]
    info = json.loads(p.stdout)
    assert info['ui_scale'] == '1.25' and info['ui_scale_effective'] == 1.25
    assert info['viewport_class'] == 'compact' and info['fit_main'] == [1034, 672] and info['simulated'] is True
    for args, needle in ((('--ui-info', '--ui-scale', '9'), '参数错误'),
                         (('--ui-info', '--ui-scale', 'abc'), '参数错误'),
                         (('--ui-info', '--ui-scale='), '参数错误'),
                         (('--realscreen', '--ui-scale='), '参数错误'),
                         (('--ui-scale', '1.25'), '仅用于 --ui-info 或 --realscreen'),
                         (('--sim-workarea', '1366x728'), '仅用于 --ui-info 或 --realscreen'),
                         (('--realscreen', '--sim-workarea', 'bad'), '参数错误')):
        r = run(*args)
        assert r.returncode == 2, (args, r.returncode, r.stdout[-200:], r.stderr[-200:])
        assert needle in r.stdout + r.stderr, (args, needle, r.stdout, r.stderr)
    h = run('--help')
    assert h.returncode == 0 and '--ui-scale' in h.stdout and '--sim-workarea' in h.stdout


def test_c2_invalid_cli_exits_before_engine_assets_or_tk(tmp_path):
    """非法 --ui-scale/--sim-workarea/空 scale：在导入 TkApp/启动引擎/读镜像前 exit2（reviewer m5 运行时审计）。"""
    script = tmp_path / 'cli_audit.py'
    script.write_text('\n'.join([
        'import io, json, sys, contextlib',
        'sys.path.insert(0, %r)' % REPO,
        'import run_ui',
        'opened = []',
        'def _hook(ev, args):',
        '    if ev == "open" and isinstance(args[0], str) and not args[0].endswith((".py", ".pyc", ".pyd", ".dll")):',
        '        opened.append(str(args[0]))',
        'sys.addaudithook(_hook)',
        'buf = io.StringIO(); rcs = []',
        'for argv in (["--realscreen", "--sim-workarea", "bad"], ["--realscreen", "--ui-scale", "9"], ["--ui-scale=", "--ui-info"]):',
        '    with contextlib.redirect_stdout(buf):',
        '        rcs.append(run_ui.main(argv))',
        'mods = {k: k in sys.modules for k in ["tkinter", "PIL", "unicorn", "k3ii.ui.app", "k3ii.ui.session", "k3ii.ui.input", "k3ii.ui.viewport"]}',
        'print("__CLIAUDIT__" + json.dumps({"rcs": rcs, "mods": mods, "opened": opened}))',
    ]), encoding='utf-8')
    env = dict(os.environ); env['PYTHONPATH'] = REPO + os.pathsep + env.get('PYTHONPATH', '')
    env.setdefault('PYTHONUTF8', '1')
    p = subprocess.run([sys.executable, '-B', '-u', str(script)], cwd=REPO, env=env, capture_output=True,
                       text=True, encoding='utf-8', errors='replace', timeout=30)
    assert p.returncode == 0, p.stderr[-1000:]
    line = [ln for ln in p.stdout.splitlines() if ln.startswith('__CLIAUDIT__')][-1]
    audit = json.loads(line[len('__CLIAUDIT__'):])
    assert audit['rcs'] == [2, 2, 2], audit
    assert audit['mods'] == {'tkinter': False, 'PIL': False, 'unicorn': False, 'k3ii.ui.app': False,
                             'k3ii.ui.session': False, 'k3ii.ui.input': False, 'k3ii.ui.viewport': True}, audit['mods']
    joined = '\n'.join(audit['opened'])
    assert 'p0_image.bin' not in joined and 'boot.k3s' not in joined and 'frame_' not in joined, audit['opened'][:5]


def test_m4_scroll_wheel_guard_and_dial_param_break_bindings():
    """滚动宿主不能抢拨轮/参数值上的滚轮改值（M4）；控件绑定返回 break，root 也跳过这些 widget。"""
    from types import SimpleNamespace
    from k3ii.ui.app import TkApp
    calls = []
    class _Canvas:
        def yview_scroll(self, steps, what): calls.append((steps, what))
    app = TkApp.__new__(TkApp)
    dial = object(); dl = object(); pl = object()
    app._compact_mode = True; app._scroll_canvas = _Canvas()
    app._dial_canvases = {'front': dial}; app._dial_value_labels = {'front': dl}; app._param_labels = {'format': pl}
    for w in (dial, dl, pl):
        app._on_scroll_mousewheel(SimpleNamespace(widget=w, delta=120))
    assert calls == [], calls
    app._on_scroll_mousewheel(SimpleNamespace(widget=object(), delta=120))
    app._on_scroll_mousewheel(SimpleNamespace(widget=object(), delta=-120))
    app._on_scroll_mousewheel(SimpleNamespace(widget=object(), delta=20))    # 高精度滚轮 |delta|<120 → 仍 1 格
    app._on_scroll_mousewheel(SimpleNamespace(widget=object(), delta=-20))
    assert calls == [(-1, 'units'), (1, 'units'), (-1, 'units'), (1, 'units')], calls
    # 静态确认拨轮画布/值标签/参数值标签上的绑定 lambda 均返回 'break'（阻断 bindtags 继续到 '.'）。
    src = pathlib.Path(REPO, 'k3ii', 'ui', 'app.py').read_text(encoding='utf-8')
    wheel_lines = [ln.strip() for ln in src.splitlines() if '.bind("<MouseWheel>"' in ln and 'self.root.bind' not in ln]
    assert len(wheel_lines) == 3, wheel_lines
    assert all('"break"' in ln for ln in wheel_lines), wheel_lines
