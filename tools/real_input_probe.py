#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""v35 C3 可重复真实输入探针（宿主 UI；默认不自动启动；需用户把窗口置前/CUA 系统点击）。

用途：起一个真实可见 TkApp（realscreen 布局 1034×1293、REALSCREEN_KEY_ORDER；stub Session/Bridge，只测输入→宿主 UI 状态），
日志记录 LAYOUT（键中心/客户区/outer 参考）与每次 RealStatusSource.handle_key（key/page/layer/tab/root_index/sub_index/notice）。
CUA/真实鼠标点击 MENU/4WD/4WOK 后读日志与截图验证；后台 window click 或前台被拒时不要伪造通过（见 m112/m117）。
不改固件/镜像/检查点/引擎；不写检查点；默认日志 _analysis/real_input_probe.log。
"""
import argparse, json, os, pathlib, sys, tempfile, time
import tkinter as tk
ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))

def main(argv=None):
    ap = argparse.ArgumentParser(description='v35 C3 real-input host probe (manual/CUA foreground)')
    ap.add_argument('--seconds', type=float, default=90.0)
    ap.add_argument('--log', default=str(ROOT / '_analysis' / 'real_input_probe.log'))
    ap.add_argument('--ui-theme', default='origin')
    a = ap.parse_args(argv)
    from k3ii.ui import realscreen as R
    from k3ii.ui.app import TkApp
    from k3ii.ui.keylabels import REALSCREEN_KEY_ORDER
    logp = pathlib.Path(a.log); logp.parent.mkdir(parents=True, exist_ok=True)
    open(logp, 'w', encoding='utf-8').close()
    def log(msg):
        with open(logp, 'a', encoding='utf-8') as f: f.write('%s %s\n' % (time.strftime('%H:%M:%S'), msg))
    orig = R.RealStatusSource.handle_key
    def logged(self, name):
        r = orig(self, name); m = getattr(self, '_menu', None)
        log('INPUT key=%s ret=%s page=%s layer=%s tab=%s root_index=%s sub_index=%s notice=%r' % (
            name, r, getattr(self, 'page', None), getattr(m, 'layer', None), getattr(m, 'tab_code', None),
            getattr(m, 'root_index', None), getattr(m, 'sub_index', None), getattr(m, 'notice', '') if getattr(self, 'page', '') == 'menu' else ''))
        return r
    R.RealStatusSource.handle_key = logged
    class S:
        boot_kind = 'stub'
        def state(self): return {'boot': 'stub', 'ins': 0, 'tick': 123, 'fw_tick': 0, 'stop': '-', 'frames': 0, 'keys': 'clean'}
        def close(self): pass
    class Br:
        dirty = False
        def ensure_clean(self): return {'recovered': False}
        def tap_matrix(self, name): return {'name': name, 'group': 0, 'bit': 0, 'mask': 1, 'down': {'press': 1}, 'up': {'release': 1}}
        def tap(self, name, mode): return {'name': name, 'up_status': [0] * 13, 'down_bit': 0, 'up_bit': 0}
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='k3ii_input_probe_'))
    app = TkApp(S(), Br(), R.RealStatusSource(tmp / 'frame.png'), auto_capture=False, screen_box=(480, 320), key_box=(640, 132),
                key_order=REALSCREEN_KEY_ORDER, poll_ms=60000, main_size=(1034, 1293), ui_theme=a.ui_theme)
    def dump_layout():
        centers = {k: [int(app._key_rects[i][0] + app._key_rects[i][2] // 2), int(app._key_rects[i][1] + app._key_rects[i][3] // 2)] for i, k in enumerate(app.key_order)}
        info = {'key_centers_client': centers, 'geometry': app.root.geometry(), 'client_wh': [app.root.winfo_width(), app.root.winfo_height()],
                'rootxy': [app.root.winfo_rootx(), app.root.winfo_rooty()], 'compact': app._compact_mode, 'size': list(app._main_size),
                'pos': list(app._main_pos or []), 'canvas_rootxy': [app.key_canvas.winfo_rootx(), app.key_canvas.winfo_rooty()]}
        log('LAYOUT ' + json.dumps(info, ensure_ascii=False))
    app.root.after(800, dump_layout)
    app.root.after(int(max(5.0, a.seconds) * 1000), lambda: (log('WATCHDOG close'), app.close()))
    log('START visible C3 probe (manual/CUA foreground; not auto-clicking)')
    app.run()
    log('END probe')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
