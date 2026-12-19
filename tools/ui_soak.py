#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""v35 C4 UI soak（stdlib+ctypes Win32；不依赖 psutil/PyInstaller）：真实 run_ui --realscreen 四窗、auto 帧、内存/CPU/句柄/GDI、bounds 稳定性。

用法（本机 Windows；从仓库根运行）：
  python tools/ui_soak.py --self-test
  python tools/ui_soak.py --seconds 30 --interval 5 --out _analysis/ui_soak_30 --tag auto30 --panels
输出：<out>.json（schema ui-soak-v1）、<out>.csv、<out>.log（run_ui stdout/stderr）。
不合成输入、不改固件/镜像/检查点；--auto 真实 run_ui 自动抓帧，交互（菜单点击）不在本脚本伪造，C3 负结果见 m112。
"""
import argparse, csv, ctypes, hashlib, json, os, pathlib, subprocess, sys, time
from ctypes import wintypes
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]

user32 = ctypes.WinDLL('user32', use_last_error=True)
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
psapi = ctypes.WinDLL('psapi', use_last_error=True)
dwmapi = ctypes.WinDLL('dwmapi', use_last_error=True)

class RECT(ctypes.Structure):
    _fields_ = [('left', ctypes.c_long), ('top', ctypes.c_long), ('right', ctypes.c_long), ('bottom', ctypes.c_long)]

class PMC(ctypes.Structure):
    _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD),
                ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),
                ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t),
                ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t), ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t),
                ('PrivateUsage', ctypes.c_size_t)]

WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

# 显式 Win32 原型（避免 64-bit HANDLE 被默认 c_int 截断；reviewer C4 N1）。
try:
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]; kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4; kernel32.GetProcessTimes.restype = wintypes.BOOL
    kernel32.GetProcessHandleCount.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]; kernel32.GetProcessHandleCount.restype = wintypes.BOOL
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]; psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    user32.GetGuiResources.argtypes = [wintypes.HANDLE, wintypes.DWORD]; user32.GetGuiResources.restype = wintypes.DWORD
    dwmapi.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
    dwmapi.DwmGetWindowAttribute.restype = wintypes.LONG
except Exception:
    pass


def work_area():
    r = RECT()
    ok = user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0)
    if ok and r.right - r.left >= 320 and r.bottom - r.top >= 240:
        return [int(r.left), int(r.top), int(r.right - r.left), int(r.bottom - r.top)]
    return [0, 0, int(user32.GetSystemMetrics(0)), int(user32.GetSystemMetrics(1))]


def list_windows(pid):
    out = []
    def cb(hwnd, _):
        p = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            cls = ctypes.create_unicode_buffer(128)
            user32.GetClassNameW(hwnd, cls, 128)
            r = RECT(); user32.GetWindowRect(hwnd, ctypes.byref(r))
            w, h = int(r.right - r.left), int(r.bottom - r.top)
            raw = [int(r.left), int(r.top), w, h]
            vis = raw
            try:
                vr = RECT()
                if dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(vr), ctypes.sizeof(RECT)) == 0:   # DWMWA_EXTENDED_FRAME_BOUNDS
                    vw, vh = int(vr.right - vr.left), int(vr.bottom - vr.top)
                    if vw > 50 and vh > 50: vis = [int(vr.left), int(vr.top), vw, vh]
            except Exception:
                pass
            if w > 50 and h > 50:
                out.append({'hwnd': int(hwnd), 'title': buf.value, 'class': cls.value,
                            'bounds': raw, 'visible_bounds': vis})
        return True
    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return sorted(out, key=lambda x: (x['bounds'][0], x['bounds'][1], x['title']))


def _ft(ft):
    return ((int(ft.dwHighDateTime) << 32) | int(ft.dwLowDateTime)) / 1e7


def proc_metrics(pid):
    h = kernel32.OpenProcess(0x1410, False, pid)   # QUERY_INFORMATION|VM_READ|QUERY_LIMITED
    if not h:
        return None
    try:
        pmc = PMC(); pmc.cb = ctypes.sizeof(PMC)
        if not psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb): return None
        c, e, k, u = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
        if not kernel32.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(k), ctypes.byref(u)): return None
        handles = wintypes.DWORD()
        if not kernel32.GetProcessHandleCount(h, ctypes.byref(handles)): return None
        gdi = int(user32.GetGuiResources(h, 0)); usr = int(user32.GetGuiResources(h, 1))
        if pmc.WorkingSetSize <= 0 or pmc.PrivateUsage <= 0 or pmc.PeakWorkingSetSize <= 0: return None
        return {'working_mb': round(pmc.WorkingSetSize / 1048576.0, 2),
                'peak_working_mb': round(pmc.PeakWorkingSetSize / 1048576.0, 2),
                'private_mb': round(pmc.PrivateUsage / 1048576.0, 2),
                'pagefile_mb': round(pmc.PagefileUsage / 1048576.0, 2),
                'kernel_s': round(_ft(k), 2), 'user_s': round(_ft(u), 2),
                'cpu_s': round(_ft(k) + _ft(u), 2),
                'handles': int(handles.value), 'gdi': gdi, 'user_objects': usr}
    finally:
        kernel32.CloseHandle(h)


def _digest(path):
    try:
        st = path.stat()
        h = hashlib.sha256()
        with open(path, 'rb') as f:
            for b in iter(lambda: f.read(1024 * 1024), b''):
                h.update(b)
        return {'mtime_ns': st.st_mtime_ns, 'size': st.st_size, 'sha256': h.hexdigest()[:16]}
    except OSError:
        return None


def frame_snapshot():
    out = {}
    for p in sorted((ROOT / '_analysis').glob('frame*.png')):
        d = _digest(p)
        if d is not None:
            out[p.name] = d
    return out


def build_cmd(args):
    cmd = [sys.executable, '-u', 'run_ui.py', '--realscreen', '--ui-theme', args.theme]
    if args.auto:
        cmd.append('--auto')
    if args.panels:
        cmd += ['--float-monitor', '--body-window', '--controls-window']
    if args.sim_workarea:
        cmd += ['--sim-workarea', args.sim_workarea]
    if args.ui_scale and args.ui_scale != 'auto':
        cmd += ['--ui-scale', args.ui_scale]
    return cmd


def soak_work_area(args, real=None):
    """返回 (checked_work_area, real_work_area)；`--sim-workarea WxH` 时以模拟工作区作为越界判据（显式模拟）。"""
    real = list(real) if real is not None else work_area()
    sim = getattr(args, 'sim_workarea', None)
    if not sim:
        return real, real
    s = str(sim).strip().lower().replace('×', 'x')
    parts = s.split('x')
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
        raise ValueError('sim-workarea 格式应为 WxH: %r' % (sim,))
    w, h = int(parts[0]), int(parts[1])
    if w < 320 or h < 240:
        raise ValueError('sim-workarea 至少 320x240: %r' % (sim,))
    return [0, 0, w, h], real


def summarize(samples, work, args, state):
    reasons = []
    ws = [s['metrics']['working_mb'] for s in samples if s.get('metrics')]
    priv = [s['metrics']['private_mb'] for s in samples if s.get('metrics')]
    cpu = [s['metrics']['cpu_s'] for s in samples if s.get('metrics')]
    handles = [s['metrics']['handles'] for s in samples if s.get('metrics')]
    gdi = [s['metrics']['gdi'] for s in samples if s.get('metrics')]
    alive_end = bool(samples and samples[-1]['alive'])
    diagrams = [s.get('windows') or [] for s in samples]   # 保留空窗采样，不能在计数里被过滤掉
    base = diagrams[0] if diagrams else []
    last = diagrams[-1] if diagrams else []
    def _wb(w): return w.get('visible_bounds') or w['bounds']   # DWM 可见外框；旧样本回退 GetWindowRect
    bounds_key = lambda ws_: sorted((w['title'], tuple(_wb(w))) for w in ws_)
    bounds_stable = bool(base) and all(bounds_key(w) == bounds_key(base) for w in diagrams[1:])
    in_work = True
    for ws_ in diagrams:
        for w in ws_:
            x, y, ww, hh = _wb(w)
            if x < work[0] or y < work[1] or x + ww > work[0] + work[2] or y + hh > work[1] + work[3]:
                in_work = False
    raw_in_work = True
    for ws_ in diagrams:
        for w in ws_:
            x, y, ww, hh = w['bounds']
            if x < work[0] or y < work[1] or x + ww > work[0] + work[2] or y + hh > work[1] + work[3]:
                raw_in_work = False
    expected_n = 4 if args.panels else 1
    if not alive_end: reasons.append('process not alive at final sample')
    if any(not s.get('alive') for s in samples): reasons.append('process died during soak')
    if not samples: reasons.append('no samples')
    elif any(len(w) != expected_n for w in diagrams):
        reasons.append('window count mismatch: %r (expected %d at every sample)' % ([len(w) for w in diagrams], expected_n))
    if not bounds_stable: reasons.append('window bounds changed after settle')
    if not in_work: reasons.append('window bounds left work area')
    if not ws: reasons.append('no memory samples')
    miss_metrics = [s.get('t_s') for s in samples if s.get('alive') and not s.get('metrics')]
    if miss_metrics: reasons.append('metrics missing at samples: %r' % (miss_metrics[:5],))
    auto_updates = state.get('auto_updates', 0)
    auto_samples = state.get('auto_update_samples', 0)
    # 每次 auto 抓帧会用相同字节重写 PNG（示意屏内容不含 tick），所以 mtime 变化也计为一次帧写；
    # 几乎所有采样点都观察到写盘才算“auto 连续”：允许最多 1 个采样边界（启动/收尾抖动）未命中；
    # 首采样已能含启动抓帧，故 2 采样小窗要求 2/2，6/18/60 采样要求 ≥5/17/59。
    if args.auto and auto_samples < max(2, len(samples) - 1):
        reasons.append('auto frame writes not sustained: %d/%d samples changed' % (auto_samples, len(samples)))
    return {'alive_end': alive_end, 'expected_windows': expected_n, 'window_counts': [len(w) for w in diagrams],
            'windows_initial': base, 'windows_final': last, 'bounds_stable_after_settle': bounds_stable,
            'all_bounds_in_workarea': in_work, 'all_getwindowrect_in_workarea': raw_in_work,
            'bounds_basis': 'visible_bounds (DWM extended frame; fallback bounds for old samples)',
            'working_mb_min': min(ws) if ws else None,
            'working_mb_max': max(ws) if ws else None, 'working_mb_first': ws[0] if ws else None,
            'working_mb_last': ws[-1] if ws else None, 'private_mb_min': min(priv) if priv else None,
            'private_mb_max': max(priv) if priv else None, 'private_mb_first': priv[0] if priv else None,
            'private_mb_last': priv[-1] if priv else None, 'cpu_start_s': cpu[0] if cpu else None,
            'cpu_end_s': cpu[-1] if cpu else None, 'cpu_delta_s': round(cpu[-1] - cpu[0], 2) if len(cpu) > 1 else None,
            'handles_min': min(handles) if handles else None, 'handles_max': max(handles) if handles else None,
            'gdi_min': min(gdi) if gdi else None, 'gdi_max': max(gdi) if gdi else None,
            'auto_updates': auto_updates, 'auto_update_samples': auto_samples, 'frames': state.get('frames', {}),
            'samples': len(samples), 'fail_reasons': reasons, 'pass': not reasons}


def close_proc(proc):
    if proc.poll() is not None:
        return
    wins = list_windows(proc.pid)
    for w in wins:
        try: user32.PostMessageW(w['hwnd'], 0x0010, 0, 0)   # WM_CLOSE
        except Exception: pass
    deadline = time.time() + 5
    while time.time() < deadline and proc.poll() is None:
        time.sleep(0.15)
    if proc.poll() is None:
        proc.terminate()
        try: proc.wait(timeout=3)
        except Exception: proc.kill()


def self_test():
    ass = {'schema': 'ui-soak-v1', 'ok': True}
    work = work_area()
    assert work[2] >= 320 and work[3] >= 240, work
    synth = [{'t_s': 0.0, 'alive': True, 'windows': [{'title': 'main', 'bounds': [work[0] + 8, work[1] + 8, 1034, 1293]}],
              'metrics': {'working_mb': 100.0, 'private_mb': 80.0, 'cpu_s': 1.0, 'handles': 300, 'gdi': 50}}, 
             {'t_s': 5.0, 'alive': True, 'windows': [{'title': 'main', 'bounds': [work[0] + 8, work[1] + 8, 1034, 1293]}],
              'metrics': {'working_mb': 101.0, 'private_mb': 81.0, 'cpu_s': 1.5, 'handles': 301, 'gdi': 51}}]
    ns = argparse.Namespace(seconds=5, auto=False, panels=False)
    s = summarize(synth, work, ns, {'auto_updates': 0, 'frames': {}})
    assert s['pass'] and s['bounds_stable_after_settle'] and s['all_bounds_in_workarea'], s
    assert abs(s['working_mb_max'] - 101.0) < 1e-6 and abs(s['cpu_delta_s'] - 0.5) < 1e-6
    wm = proc_metrics(os.getpid())
    assert wm and wm['working_mb'] > 0 and wm['handles'] > 0, wm
    self_dir = list_windows(os.getpid())
    assert isinstance(self_dir, list)
    print(json.dumps({'self_test': 'PASS', 'schema': 'ui-soak-v1', 'work_area': work, 'self_metrics': wm,
                      'helpers': ['list_windows', 'proc_metrics', 'frame_snapshot', 'summarize', 'build_cmd']}, ensure_ascii=False))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description='v35 C4 UI soak（真实 run_ui，不假造交互）')
    ap.add_argument('--seconds', type=float, default=30.0)
    ap.add_argument('--interval', type=float, default=5.0)
    ap.add_argument('--settle', type=float, default=3.0)
    ap.add_argument('--out', default=None, help='输出前缀（不含扩展名；默认 _analysis/ui_soak_<tag>）')
    ap.add_argument('--tag', default='auto30')
    ap.add_argument('--theme', default='origin', choices=('origin', 'daylight', 'nordic', 'midnight', 'forest'))
    ap.add_argument('--panels', action='store_true', help='同时打开 float/body/controls 三面板（四窗）')
    ap.add_argument('--no-panels', dest='panels', action='store_false'); ap.set_defaults(panels=False)
    ap.add_argument('--auto', action='store_true', default=True, help='给 run_ui 传 --auto（真实自动抓帧）')
    ap.add_argument('--no-auto', dest='auto', action='store_false')
    ap.add_argument('--sim-workarea', default=None)
    ap.add_argument('--ui-scale', default=None)
    ap.add_argument('--self-test', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--replace', action='store_true', help='允许覆盖既有 out 前缀的 json/csv/log')
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    cmd = build_cmd(args)
    if args.dry_run:
        print(json.dumps({'cmd': cmd, 'seconds': args.seconds, 'interval': args.interval, 'panels': args.panels, 'auto': args.auto}, ensure_ascii=False))
        return 0
    out_prefix = pathlib.Path(args.out) if args.out else (ROOT / '_analysis' / ('ui_soak_' + args.tag))
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    log_path = out_prefix.with_suffix('.log')
    csv_path = out_prefix.with_suffix('.csv')
    json_path = out_prefix.with_suffix('.json')
    existing = [str(p) for p in (log_path, csv_path, json_path) if p.exists()]
    if existing and not args.replace:
        print(json.dumps({'schema': 'ui-soak-v1', 'ok': False, 'blocked': 'out files exist; use --replace', 'existing': existing}, ensure_ascii=False)); return 2
    try:
        try: ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except Exception: pass
    except Exception: pass
    try:
        work, real_work = soak_work_area(args)
    except ValueError as exc:
        print(json.dumps({'schema': 'ui-soak-v1', 'ok': False, 'blocked': str(exc)}, ensure_ascii=False)); return 2
    t_wall = datetime.now(timezone.utc).astimezone().isoformat(timespec='seconds')
    frames_before = frame_snapshot()
    state = {'auto_updates': 0, 'frames': {}}
    samples = []
    logf = open(log_path, 'w', encoding='utf-8', errors='replace')
    proc = subprocess.Popen(cmd, cwd=str(ROOT), stdout=logf, stderr=subprocess.STDOUT,
                            creationflags=getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0))
    prev_frames = frames_before
    try:
        deadline_settle = time.time() + max(0.5, args.settle)
        while time.time() < deadline_settle and proc.poll() is None:
            time.sleep(0.05)
    except Exception:
        pass
    t0 = time.time()
    regress = []
    try:
        next_t = time.time()
        while True:
            elapsed = time.time() - t0
            if elapsed >= args.seconds:
                break
            now = time.time()
            if now >= next_t:
                alive = proc.poll() is None
                wins = list_windows(proc.pid) if alive else []
                met = proc_metrics(proc.pid) if alive else None
                cur = frame_snapshot()
                changed_here = False
                for name, meta in cur.items():
                    old = prev_frames.get(name)
                    if old is None or old['sha256'] != meta['sha256'] or old['mtime_ns'] != meta['mtime_ns']:
                        state['auto_updates'] += 1
                        changed_here = True
                        state['frames'].setdefault(name, {'changes': 0, 'last_size': None})
                        state['frames'][name]['changes'] += 1
                        state['frames'][name]['last_size'] = meta['size']
                if changed_here:
                    state['auto_update_samples'] = state.get('auto_update_samples', 0) + 1
                prev_frames = cur
                samples.append({'t_s': round(elapsed, 2), 'alive': alive, 'windows': wins, 'metrics': met,
                                'frame_files': sorted(cur)})
                next_t += args.interval
            time.sleep(0.2)
    finally:
        close_proc(proc)
        logf.close()
    # 最终样本（关闭前状态由上一循环样本代表；这里记录 exit code）
    exit_code = proc.poll()
    summary = summarize(samples, work, args, state)
    summary['exit_code'] = exit_code
    if exit_code != 0:
        summary['pass'] = False; summary['fail_reasons'].append('run_ui exit code %r (expected 0)' % exit_code)
    doc = {'schema': 'ui-soak-v1', 'wall_time': t_wall, 'seconds_requested': args.seconds,
           'interval_s': args.interval, 'settle_s': args.settle, 'cmd': cmd, 'cwd': str(ROOT),
           'work_area': work, 'real_work_area': real_work, 'simulated_workarea': bool(getattr(args, 'sim_workarea', None)),
           'platform': sys.platform, 'python': sys.version.split()[0],
           'artifacts': {'log': str(log_path), 'csv': str(csv_path), 'json': str(json_path)},
           'interaction': 'none（本脚本不伪造输入；C3 CUA 前台被拒，见 m112）',
           'summary': summary, 'samples': samples}
    json_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding='utf-8')
    fields = ['t_s', 'alive', 'window_count', 'titles', 'bounds', 'working_mb', 'private_mb', 'cpu_s', 'handles', 'gdi', 'user_objects']
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
        for s in samples:
            m = s.get('metrics') or {}
            w.writerow({'t_s': s['t_s'], 'alive': s['alive'], 'window_count': len(s['windows']),
                        'titles': ' | '.join(x['title'] for x in s['windows']),
                        'bounds': ' ; '.join('%s:%s' % (x['title'], x['bounds']) for x in s['windows']),
                        'working_mb': m.get('working_mb'), 'private_mb': m.get('private_mb'),
                        'cpu_s': m.get('cpu_s'), 'handles': m.get('handles'), 'gdi': m.get('gdi'),
                        'user_objects': m.get('user_objects')})
    print(json.dumps({'schema': 'ui-soak-v1', 'pass': summary['pass'], 'fail_reasons': summary['fail_reasons'],
                      'seconds_requested': args.seconds, 'samples': len(samples), 'auto_updates': state['auto_updates'],
                      'auto_update_samples': state.get('auto_update_samples', 0),
                      'windows_final': [(w['title'], w['bounds']) for w in summary['windows_final']],
                      'working_mb_first_last_max': [summary['working_mb_first'], summary['working_mb_last'], summary['working_mb_max']],
                      'private_mb_first_last_max': [summary['private_mb_first'], summary['private_mb_last'], summary['private_mb_max']],
                      'cpu_delta_s': summary['cpu_delta_s'], 'handles_max': summary['handles_max'], 'gdi_max': summary['gdi_max'],
                      'artifacts': doc['artifacts']}, ensure_ascii=False))
    return 0 if summary['pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
