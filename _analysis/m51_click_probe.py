# -*- coding: utf-8 -*-
"""m51：真鼠标点击复核探针（--camera 菜单键 / --realscreen DISP+LIVE）。

用法（先另起 run_ui.py --camera 或 --realscreen；桌面需可短暂置前）：
    python _analysis/m51_click_probe.py --layout camera STATE CLICK:4WU CLICK:4WD ...
    python _analysis/m51_click_probe.py --layout realscreen STATE CLICK:KEY8F ...

诚实边界：只做 UI 事件路径验证（真鼠标 mouse_event），不是固件行为证据。
守卫：每次点击前必须 (a) fg==主 Tk 窗 (b) WindowFromPoint(目标点)==key_canvas 子窗且祖先==主窗；
不满足就 SKIP（不发送鼠标事件）。窗口可能被系统换位/改宽 → 每步重找主窗/key_canvas 并重算按钮中心。
证据：--camera → frame_ui.png 白行占比（6 条带）+ mtime；--realscreen → frame_realscreen.png 的 sha256 对照四页渲染。
"""
import argparse, ctypes, hashlib, io, pathlib, shutil, sys, time
from ctypes import wintypes
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
u = ctypes.windll.user32
u.PostMessageW.argtypes = [wintypes.HWND, ctypes.c_uint, wintypes.WPARAM, wintypes.LPARAM]
FRAME_CAM = ROOT / '_analysis' / 'frame_ui.png'
FRAME_RS = ROOT / '_analysis' / 'frame_realscreen.png'
REF = ROOT / '_analysis' / 'refs'

CAMERA_ORDER = ('AF', 'S1', 'S2', 'KEY8F', 'KEY90', 'KEY91', '4WU', '4WD', '4WL', '4WR', '4WOK')
REAL_ORDER = ('AF', 'S1', 'S2', 'KEY8F', 'KEY90', 'KEY91', 'LIVE')
GRID = dict(columns=6, gap=6, pad=6, w=640, h=132)


def find_main():
    res = []
    cb_t = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def cb(h, l):
        b = ctypes.create_unicode_buffer(128); u.GetWindowTextW(h, b, 128)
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


def grid_rects(n):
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
        u.ShowWindow(main, 6); time.sleep(0.35)   # SW_MINIMIZE
        u.ShowWindow(main, 9); time.sleep(0.6)    # SW_RESTORE
        u.SetForegroundWindow(main); time.sleep(0.15)
    return u.GetForegroundWindow() == main


def cam_state():
    im = Image.open(FRAME_CAM).convert('RGB'); w, h = im.size; px = im.load()
    rows = []
    for r in range(6):
        y0 = r * h // 6; y1 = (r + 1) * h // 6; cnt = 0; tot = 0
        for y in range(y0, y1, 2):
            for x in range(0, w, 2):
                R, G, B = px[x, y]; tot += 1
                if R > 235 and G > 235 and B > 235: cnt += 1
        rows.append(round(cnt / tot, 2))
    sel = max(range(6), key=lambda i: rows[i])
    mt = time.strftime('%H:%M:%S', time.localtime(FRAME_CAM.stat().st_mtime))
    sha = hashlib.sha256(FRAME_CAM.read_bytes()).hexdigest()[:12]
    return 'rows=%s sel_band=%d mtime=%s sha=%s' % (rows, sel, mt, sha)


_RS_PAGES = None
def rs_pages():
    global _RS_PAGES
    if _RS_PAGES is None:
        sys.path.insert(0, str(ROOT))
        from k3ii.ui import realscreen as R
        def h(im):
            b = io.BytesIO(); im.save(b, 'PNG'); return hashlib.sha256(b.getvalue()).hexdigest()[:12]
        _RS_PAGES = {'status': h(R.render_status()), 'panel': h(R.render_panel()),
                     'select': h(R.render_info_select()), 'liveview': h(R.render_liveview())}
    return _RS_PAGES


def rs_state():
    data = FRAME_RS.read_bytes(); sha = hashlib.sha256(data).hexdigest()[:12]
    page = next((k for k, v in rs_pages().items() if v == sha), 'unknown')
    mt = time.strftime('%H:%M:%S', time.localtime(FRAME_RS.stat().st_mtime))
    return 'page=%s mtime=%s sha=%s' % (page, mt, sha)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--layout', choices=('camera', 'realscreen'), required=True)
    ap.add_argument('--save-dir', default=None)
    ap.add_argument('steps', nargs='+')
    a = ap.parse_args()
    order = CAMERA_ORDER if a.layout == 'camera' else REAL_ORDER
    pts = dict(zip(order, grid_rects(len(order))))
    state = cam_state if a.layout == 'camera' else rs_state
    savedir = pathlib.Path(a.save_dir) if a.save_dir else None
    if savedir: savedir.mkdir(parents=True, exist_ok=True)
    seq = 0
    for st in a.steps:
        if st == 'STATE':
            print('%-7s t=%s %s | fg=%r' % ('STATE', time.strftime('%H:%M:%S'), state(), fg_info()[2]))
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
        before = state()
        u.SetCursorPos(ax, ay); time.sleep(0.22)
        u.mouse_event(2, 0, 0, 0, 0); time.sleep(0.06); u.mouse_event(4, 0, 0, 0, 0)
        t_click = time.strftime('%H:%M:%S')
        time.sleep(1.9)
        after = state()
        fg_after = 'Tk' if u.GetForegroundWindow() == main_hwnd else '0x%X' % u.GetForegroundWindow()
        print('%-7s t=%s screen=(%d,%d) guard=OK | BEFORE %s | AFTER %s | fg_after=%s' % (name, t_click, ax, ay, before, after, fg_after))
        sys.stdout.flush()
        if savedir:
            src = FRAME_CAM if a.layout == 'camera' else FRAME_RS
            shutil.copyfile(src, savedir / ('%02d_%s.png' % (seq, name)))


if __name__ == '__main__':
    main()