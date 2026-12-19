#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""v35.0 Phase D：本地分层 CI（无远端/不上传/不发布）：docs / fast / full。

docs：doc_guard + consistency_check + m41_doc_audit（秒级；不要求资产）。
fast：docs + 22 UI focused + C4 工具 + session（约 20s；需 p0_image.bin，缺则明确退出 3）。
full：docs + 全量 pytest + verify_all + verify_lv + --selfcheck（约 7 分钟；需资产；不替代正式 clean-clone reviewer 流程）。
`--list` / `--dry-run` 只看步骤；`--out DIR` 保存各步日志与 summary.json；默认把 stdio 合并打印尾部。
"""
import argparse, json, os, pathlib, subprocess, sys, tempfile, time, shutil
ROOT = pathlib.Path(__file__).resolve().parents[1]
FOCUSED = ['tests/test_ui_viewport.py', 'tests/test_ui_panel_layout.py', 'tests/test_ui_c2_responsive.py', 'tests/test_ui_hostmenu.py',
           'tests/test_ui_realscreen_menu.py', 'tests/test_ui_window_actions.py', 'tests/test_ui_body_view.py', 'tests/test_ui_realscreen.py',
           'tests/test_ui_panel_hostsync.py', 'tests/test_ui_hostparams.py', 'tests/test_ui_hostdials.py', 'tests/test_ui_window_layout.py',
           'tests/test_ui_panels.py', 'tests/test_ui_keybindings.py', 'tests/test_ui_controls_widgets.py', 'tests/test_ui_controls_panel.py',
           'tests/test_ui_matrix_keys.py', 'tests/test_ui_keylabels.py', 'tests/test_ui_ui_theme.py', 'tests/test_ui_ui_theme_app.py',
           'tests/test_ui_ui_prefs.py', 'tests/test_ui_ui_prefs_app.py', 'tests/test_c4_tooling.py', 'tests/test_ui_session.py']

def steps_for(layer):
    py = [sys.executable, '-B', '-u']
    docs = [
        ('doc_guard', py + ['tools/doc_guard.py', '--json']),
        ('consistency', py + ['_analysis/consistency_check.py']),
        ('doc_audit', py + ['_analysis/m41_doc_audit.py']),
    ]
    if layer == 'docs': return docs
    fast = docs + [('pytest_focused', py + ['-m', 'pytest'] + FOCUSED + ['-o', 'addopts=', '-p', 'no:cacheprovider', '-q'])]
    if layer == 'fast': return fast
    full = docs + [
        ('pytest_full', py + ['-m', 'pytest', '-q']),
        ('verify_all', py + ['_analysis/verify_all.py']),
        ('verify_lv', py + ['_analysis/verify_lv.py']),
        ('verify_evening', py + ['_analysis/verify_evening.py']),
        ('selfcheck', py + ['run_ui.py', '--selfcheck']),
        ('demo_fast', py + ['run_demo.py', '--fast']),
    ]
    return full

def make_env(tmpdir):
    env = dict(os.environ)
    shim = ROOT / '_analysis' / 'sandbox_shim'
    paths = [str(shim) if shim.exists() else str(ROOT), str(ROOT)]
    env['PYTHONPATH'] = os.pathsep.join(paths)
    env['TEMP'] = env['TMP'] = str(tmpdir)
    env['PYTHONUTF8'] = '1'
    env.pop('PYTHONHOME', None)
    return env

def main(argv=None):
    ap = argparse.ArgumentParser(description='v35 Phase D local layered CI')
    ap.add_argument('--layer', choices=('docs', 'fast', 'full'), default='docs')
    ap.add_argument('--list', action='store_true'); ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--json', action='store_true'); ap.add_argument('--out', default=None)
    ap.add_argument('--timeout', type=float, default=900.0)
    a = ap.parse_args(argv)
    steps = steps_for(a.layer)
    if a.list or a.dry_run:
        print(json.dumps({'schema': 'ci-local-v1', 'layer': a.layer, 'dry_run': True,
                          'steps': [{'name': n, 'cmd': c} for n, c in steps]}, ensure_ascii=False, indent=2)); return 0
    if a.layer in ('fast', 'full') and not (ROOT / '_analysis' / 'p0_image.bin').exists():
        print(json.dumps({'schema': 'ci-local-v1', 'layer': a.layer, 'ok': False, 'blocked': 'missing _analysis/p0_image.bin（required asset）'}, ensure_ascii=False)); return 3
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='dsh_ci_'))
    outdir = pathlib.Path(a.out).resolve() if a.out else None
    if outdir: outdir.mkdir(parents=True, exist_ok=True)
    env = make_env(tmp); results = []; t0 = time.time()
    try:
        for name, cmd in steps:
            st = time.time()
            try:
                p = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=a.timeout)
                rc, out, err, timed_out = p.returncode, p.stdout, p.stderr, False
            except subprocess.TimeoutExpired as exc:
                rc, out, err, timed_out = 124, (exc.stdout or ''), (exc.stderr or ''), True
            dt = round(time.time() - st, 2)
            results.append({'name': name, 'rc': rc, 'seconds': dt, 'timed_out': timed_out,
                            'stdout_tail': (out or '')[-1200:], 'stderr_tail': (err or '')[-1200:]})
            if outdir:
                (outdir / (name + '.log')).write_text((out or '') + ('\n[STDERR]\n' + err if err else ''), encoding='utf-8')
            if rc != 0: break
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ok = bool(results) and all(r['rc'] == 0 for r in results) and len(results) == len(steps)
    doc = {'schema': 'ci-local-v1', 'layer': a.layer, 'ok': ok, 'total_s': round(time.time() - t0, 2),
           'steps': results, 'root': str(ROOT)}
    if outdir: (outdir / 'summary.json').write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding='utf-8')
    if a.json: print(json.dumps(doc, ensure_ascii=False, indent=2))
    else:
        print('CI layer=%s: %s (%ss)' % (a.layer, 'PASS' if ok else 'FAIL', doc['total_s']))
        for r in results: print('  %-16s rc=%s %.2fs' % (r['name'], r['rc'], r['seconds']))
    return 0 if ok else 1

if __name__ == '__main__':
    raise SystemExit(main())
