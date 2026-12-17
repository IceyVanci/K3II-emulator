# -*- coding: utf-8 -*-
"""m68：Playback 11 键真实鼠标点击复核（--realscreen；v20 A4）。

用法（先另起 run_ui.py --realscreen；桌面需可短暂置前）：
    python _analysis/m68_playback_click_probe.py STATE CLICK:PLAY CLICK:KEY8F ...

守卫同 m51：每次点击前 fg==主 Tk 窗 且 WindowFromPoint(目标)==key_canvas 子窗 且祖先==主窗；不满足就 SKIP。
每次点击后 1.9 s 读 _analysis/frame_realscreen.png 的 sha → 页面名（覆盖 16 个可达画面：4 基础 + 8 Playback 类型/子态）。
只做 UI 事件路径验证（真鼠标 mouse_event），不是固件行为证据。
"""
import argparse, ctypes, hashlib, io, pathlib, shutil, sys, time
from ctypes import wintypes
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
u = ctypes.windll.user32
u.PostMessageW.argtypes = [wintypes.HWND, ctypes.c_uint, wintypes.WPARAM, wintypes.LPARAM]
FRAME_RS = ROOT / '_analysis' / 'frame_realscreen.png'
GRID = dict(columns=6, gap=6, pad=6, w=640, h=132)

from k3ii.ui.keylabels import REALSCREEN_KEY_ORDER as REAL_ORDER  # 11 keys


def find_main():
    res = []
    cb_t = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def cb(h, l):
        b = ctypes.create_unicode_buffer(160); u.GetWindowTextW(h, b, 160)
        if b.value == 'PENTAX K-3 II 固件模拟器 · 虚拟界面': res.append(h)
        return True
    u.EnumWindows(cb_t(cb), 0)
    return res[0] if res else None


def find_keycanvas(main):
    found = []
    cb_t = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def cb(h, l):
        c = ctypes.create_unicode_buffer(64); u.GetClassNameW(h, c, 64)
        cr = wintypes.RECT(); u.GetClientRect(h, ctypes.byref(cr))
        if c.value == 'TkChild' and cr.right == 640 and cr.bottom == 132: found.append(h)
        return True
    u.EnumChildWindows(main, cb_t(cb), 0)
    return found[0] if found else None


def grid_centers(n):
    cols, gap, pad, W, H = GRID['columns'], GRID['gap'], GRID['pad'], GRID['w'], GRID['h']
    rows = (n + cols - 1) // cols
    cell_w = (W - 2 * pad - gap * (cols - 1)) // cols
    cell_h = (H - 2 * pad - gap * (rows - 1)) // rows
    out = []
    for i in range(n):
        r, c = divmod(i, cols)
        x = pad + c * (cell_w + gap); y = pad + r * (cell_h + gap)
        out.append((x + cell_w // 2, y + cell_h // 2))
    return out


def cls_at(x, y):
    wh = u.WindowFromPoint(wintypes.POINT(x, y))
    c = ctypes.create_unicode_buffer(64); u.GetClassNameW(wh, c, 64)
    return c.value, wh, u.GetAncestor(wh, 2)


def fg_info():
    h = u.GetForegroundWindow(); b = ctypes.create_unicode_buffer(80); u.GetWindowTextW(h, b, 80)
    c = ctypes.create_unicode_buffer(64); u.GetClassNameW(h, c, 64)
    return h, c.value, b.value[:28]


def raise_tk(main):
    for _ in range(3):
        if u.GetForegroundWindow() == main: return True
        u.ShowWindow(main, 6); time.sleep(0.35)
        u.ShowWindow(main, 9); time.sleep(0.6)
        u.SetForegroundWindow(main); time.sleep(0.15)
    return u.GetForegroundWindow() == main


_PAGES = None
def pages():
    global _PAGES
    if _PAGES is None:
        from k3ii.ui import realscreen as R
        def h(im):
            b = io.BytesIO(); im.save(b, 'PNG'); return hashlib.sha256(b.getvalue()).hexdigest()[:12]
        m = {'status': R.render_status(), 'panel': R.render_panel(), 'select': R.render_info_select(),
             'liveview': R.render_liveview(), 'pb_std': R.render_pb_standard(), 'pb_none': R.render_pb_none(),
             'pb_hist': R.render_pb_hist('bright'), 'pb_hist_rgb': R.render_pb_hist('rgb'),
             'pb_detail_p1': R.render_pb_detail(1), 'pb_detail_p2': R.render_pb_detail(2),
             'pb_detail_movie': R.render_pb_detail_movie()}
        _PAGES = {h(im): name for name, im in m.items()}
        for i in range(len(R.PB_DISPLAY_MODES)):
            _PAGES[h(R.render_pb_select(i))] = 'pb_select%d' % i
    return _PAGES


def rs_state():
    data = FRAME_RS.read_bytes(); sha = hashlib.sha256(data).hexdigest()[:12]
    page = pages().get(sha, 'unknown')
    mt = time.strftime('%H:%M:%S', time.localtime(FRAME_RS.stat().st_mtime))
    return 'page=%s mtime=%s sha=%s' % (page, mt, sha)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--save-dir', default=None)
    ap.add_argument('steps', nargs='+')
    a = ap.parse_args()
    pts = dict(zip(REAL_ORDER, grid_centers(len(REAL_ORDER))))
    savedir = pathlib.Path(a.save_dir) if a.save_dir else None
    if savedir: savedir.mkdir(parents=True, exist_ok=True)
    seq = 0
    for st in a.steps:
        if st == 'STATE':
            print('%-7s t=%s %s | fg=%r' % ('STATE', time.strftime('%H:%M:%S'), rs_state(), fg_info()[2]))
            sys.stdout.flush(); continue
        if not st.startswith('CLICK:'):
            print('unknown step', st); continue
        name = st.split(':', 1)[1]
        if name not in pts:
            print('%-7s UNKNOWN KEY (available %s)' % (name, sorted(pts))); continue
        if not raise_tk(find_main() or 0):
            print('%-7s SKIP(no-foreground) t=%s fg=%r' % (name, time.strftime('%H:%M:%S'), fg_info()[2])); continue
        main_hwnd = find_main(); canvas = find_keycanvas(main_hwnd)
        if not main_hwnd or not canvas:
            print('%-7s SKIP(no-window)' % name); continue
        rc = wintypes.RECT(); u.GetWindowRect(canvas, ctypes.byref(rc))
        cx, cy = pts[name]; ax, ay = rc.left + cx, rc.top + cy
        c, wh, root = cls_at(ax, ay)
        if not (c == 'TkChild' and wh == canvas and root == main_hwnd and u.GetForegroundWindow() == main_hwnd):
            print('%-7s SKIP(guard) t=%s at=(%d,%d) hit=%s wh==canvas:%s root==main:%s fg=%r' % (name, time.strftime('%H:%M:%S'), ax, ay, c, wh == canvas, root == main_hwnd, fg_info()[2])); continue
        seq += 1
        before = rs_state()
        u.SetCursorPos(ax, ay); time.sleep(0.22)
        u.mouse_event(2, 0, 0, 0, 0); time.sleep(0.06); u.mouse_event(4, 0, 0, 0, 0)
        t_click = time.strftime('%H:%M:%S')
        time.sleep(1.9)
        after = rs_state()
        fg_after = 'Tk' if u.GetForegroundWindow() == main_hwnd else '0x%X' % u.GetForegroundWindow()
        print('%-7s t=%s screen=(%d,%d) guard=OK | BEFORE %s | AFTER %s | fg_after=%s' % (name, t_click, ax, ay, before, after, fg_after))
        sys.stdout.flush()
        if savedir:
            shutil.copyfile(FRAME_RS, savedir / ('%02d_%s.png' % (seq, name)))


if __name__ == '__main__':
    main()
