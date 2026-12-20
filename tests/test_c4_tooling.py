# -*- coding: utf-8 -*-
"""v35.0 Phase C4：工具脚本自检（soak 合成/干跑、便携计划、pythonw 无控制台入口）。不启动可见 UI 长稳；真实 30/90/300s 见 m113 与 _analysis/ui_soak_*。"""

import importlib.util
import json
import os
import pathlib
import subprocess
import sys
from types import SimpleNamespace

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _run_tool(script, *args, timeout=30):
    env = dict(os.environ); env['PYTHONPATH'] = str(ROOT) + os.pathsep + env.get('PYTHONPATH', '')
    env.setdefault('PYTHONUTF8', '1')
    return subprocess.run([sys.executable, '-B', '-u', str(ROOT / 'tools' / script)] + list(args),
                          cwd=str(ROOT), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)


def test_soak_self_test_and_dry_run(tmp_path):
    p = _run_tool('ui_soak.py', '--self-test')
    assert p.returncode == 0, p.stderr[-1000:]
    d = json.loads(p.stdout.strip().splitlines()[-1])
    assert d['self_test'] == 'PASS' and d['schema'] == 'ui-soak-v1'
    assert d['work_area'][2] >= 320 and d['work_area'][3] >= 240
    assert d['self_metrics']['working_mb'] > 0 and d['self_metrics']['handles'] > 0
    q = _run_tool('ui_soak.py', '--dry-run', '--panels', '--sim-workarea', '1366x728', '--ui-scale', '1.25')
    assert q.returncode == 0, q.stderr[-1000:]
    cmd = json.loads(q.stdout)['cmd']
    assert '--realscreen' in cmd and '--auto' in cmd and '--float-monitor' in cmd and '--controls-window' in cmd
    assert '--sim-workarea' in cmd and '1366x728' in cmd and '1.25' in cmd
    assert not any('tools/ui_soak.py' in str(x) and '--seconds' in str(x) for x in cmd)
    # simulated workarea 作为越界判据；真实工作区另记；非法 sim 拒绝。
    spec = importlib.util.spec_from_file_location('c4_soak_mod', ROOT / 'tools' / 'ui_soak.py')
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    assert mod.soak_work_area(SimpleNamespace(sim_workarea='1366x728'), [0, 0, 2560, 1392]) == ([0, 0, 1366, 728], [0, 0, 2560, 1392])
    assert mod.soak_work_area(SimpleNamespace(sim_workarea=None), [0, 0, 2560, 1392]) == ([0, 0, 2560, 1392], [0, 0, 2560, 1392])
    for bad in ('bad', '1366x239', '1_366x728'):
        try:
            mod.soak_work_area(SimpleNamespace(sim_workarea=bad), [0, 0, 2560, 1392]); raise AssertionError('accepted ' + bad)
        except ValueError:
            pass
    # 既有输出未 --replace 时必须拒绝（在启动 UI 之前），不得静默覆盖。
    pre = tmp_path / 'existing'
    for ext in ('.json', '.csv', '.log'): (pre.parent).mkdir(parents=True, exist_ok=True); pathlib.Path(str(pre) + ext).write_text('x', encoding='utf-8')
    blk = _run_tool('ui_soak.py', '--seconds', '1', '--out', str(pre))
    assert blk.returncode == 2 and 'use --replace' in blk.stdout, (blk.returncode, blk.stdout[-200:])


def test_soak_summarize_failure_paths(tmp_path):
    spec = importlib.util.spec_from_file_location('c4_ui_soak', ROOT / 'tools' / 'ui_soak.py')
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    work = (0, 0, 2560, 1392)
    args = type('A', (), {'seconds': 30, 'auto': True, 'panels': False})()
    def sample(t, alive, x, y, cpu, mem):
        return {'t_s': t, 'alive': alive, 'windows': [{'title': 'main', 'bounds': [x, y, 1034, 1293]}],
                'metrics': {'working_mb': mem, 'private_mb': mem - 10, 'cpu_s': cpu, 'handles': 300, 'gdi': 50}}
    good = [sample(0, True, 8, 8, 1.0, 100), sample(5, True, 8, 8, 1.5, 101)]
    ok = mod.summarize(good, work, args, {'auto_updates': 10, 'auto_update_samples': 2, 'frames': {}})
    assert ok['pass'] and ok['bounds_stable_after_settle'] and ok['all_bounds_in_workarea']
    assert ok['working_mb_max'] == 101 and ok['cpu_delta_s'] == 0.5 and ok['handles_max'] == 300
    changed = [good[0], sample(5, True, 400, 8, 1.5, 101)]
    bad1 = mod.summarize(changed, work, args, {'auto_updates': 10, 'auto_update_samples': 2, 'frames': {}})
    assert not bad1['pass'] and any('bounds changed' in r for r in bad1['fail_reasons'])
    outside = [sample(0, True, 2000, 8, 1.0, 100), sample(5, True, 2000, 8, 1.5, 101)]
    bad2 = mod.summarize(outside, work, args, {'auto_updates': 10, 'auto_update_samples': 2, 'frames': {}})
    assert not bad2['pass'] and any('left work area' in r for r in bad2['fail_reasons'])
    # DWM 可见外框 vs raw GetWindowRect：可见界在 work 而 raw 越界时按可见口径 pass 且 raw 诊断 false；反向必须 fail。
    def with_bounds(base, raw, vis):
        return {**base, 'windows': [{'title': 'main', 'bounds': raw, 'visible_bounds': vis}]}
    raw_out = [with_bounds(good[0], [2000, 8, 1034, 1293], [8, 8, 1034, 1293]),
               with_bounds(good[1], [2000, 8, 1034, 1293], [8, 8, 1034, 1293])]
    sv = mod.summarize(raw_out, work, args, {'auto_updates': 10, 'auto_update_samples': 2, 'frames': {}})
    assert sv['pass'] and sv['all_bounds_in_workarea'] and not sv['all_getwindowrect_in_workarea'], sv
    assert 'visible_bounds' in sv['bounds_basis']
    vis_out = [with_bounds(good[0], [8, 8, 1034, 1293], [2000, 8, 1034, 1293]),
               with_bounds(good[1], [8, 8, 1034, 1293], [2000, 8, 1034, 1293])]
    bad2b = mod.summarize(vis_out, work, args, {'auto_updates': 10, 'auto_update_samples': 2, 'frames': {}})
    assert not bad2b['pass'] and any('left work area' in r for r in bad2b['fail_reasons']), bad2b
    bad3 = mod.summarize(good, work, args, {'auto_updates': 0, 'auto_update_samples': 0, 'frames': {}})
    assert not bad3['pass'] and any('auto frame writes not sustained' in r for r in bad3['fail_reasons'])
    dead = [good[0], sample(5, False, 8, 8, 1.5, 100) | {'windows': []}]
    bad4 = mod.summarize(dead, work, args, {'auto_updates': 10, 'auto_update_samples': 2, 'frames': {}})
    assert not bad4['pass'] and bad4['fail_reasons']
    # reviewer M2：中途空窗采样必须失败（旧实现把 windows=[] 过滤掉会假 PASS）；metrics 缺失也要失败。
    missing_mid = [good[0], sample(5, True, 8, 8, 1.5, 101) | {'windows': []}, good[1] | {'t_s': 10}]
    bad5 = mod.summarize(missing_mid, work, args, {'auto_updates': 10, 'auto_update_samples': 2, 'frames': {}})
    assert not bad5['pass'] and any('window count mismatch' in r for r in bad5['fail_reasons']), bad5
    assert bad5['window_counts'] == [1, 0, 1], bad5['window_counts']
    miss = [good[0], sample(5, True, 8, 8, 1.5, 101) | {'metrics': None}]
    bad6 = mod.summarize(miss, work, args, {'auto_updates': 10, 'auto_update_samples': 2, 'frames': {}})
    assert not bad6['pass'] and any('metrics missing' in r for r in bad6['fail_reasons']), bad6
    # 阈值 max(2, N-1)：2 采样需 2/2；3 采样需 ≥2；6 采样需 ≥5；允许最多 1 个边界未命中。
    three = [good[0], good[1] | {'t_s': 5}, good[1] | {'t_s': 10}]
    assert mod.summarize(three, work, args, {'auto_updates': 2, 'auto_update_samples': 2, 'frames': {}})['pass']
    assert not mod.summarize(three, work, args, {'auto_updates': 1, 'auto_update_samples': 1, 'frames': {}})['pass']
    assert not mod.summarize(good, work, args, {'auto_updates': 1, 'auto_update_samples': 1, 'frames': {}})['pass']


def test_portable_check_only_plan_assets_and_exclusions():
    p = _run_tool('build_portable.py', '--check-only', '--repo', str(ROOT), timeout=60)
    assert p.returncode == 0, p.stderr[-1500:]
    plan = json.loads(p.stdout)['plan']
    names = {g['name']: g for g in plan['groups']}
    for need in ('python_launcher', 'python_dlls', 'python_tcl', 'python_stdlib', 'runtime_third_party',
                 'project_code', 'asset_image_required', 'asset_checkpoint_optional'):
        assert need in names, need
    assert plan['total_files'] >= 1000 and plan['total_bytes'] >= 80 * 1024 * 1024
    assert names['asset_image_required']['bytes'] == 16838656
    assert plan['assets']['p0_image_bin']['size'] == 16838656 and plan['assets']['boot_k3s_included'] is True
    assert plan['fonts_included'] is False and isinstance(plan['pyinstaller_available'], bool)
    stand = names['python_stdlib']['note']
    assert 'test/idlelib/turtledemo/ensurepip/venv' in stand
    assert all('site-packages' not in s for s in names['python_stdlib']['sources'])
    assert len(names['runtime_third_party']['sources']) == 4
    assert all(pathlib.Path(s).name in ('PIL', 'pillow-12.1.1.dist-info', 'unicorn', 'unicorn-2.1.4.dist-info')
               for s in names['runtime_third_party']['sources'])
    assert 'tools' in [pathlib.Path(s).name for s in names['project_code']['sources']]
    q = _run_tool('build_portable.py', '--check-only', '--repo', str(ROOT), '--no-checkpoint', timeout=60)
    assert q.returncode == 0
    assert json.loads(q.stdout)['plan']['assets']['boot_k3s_included'] is False


@pytest.mark.skipif(os.name != 'nt', reason='Windows pythonw.exe here')
def test_run_ui_pythonw_detached_none_stdout_stderr_guard(tmp_path):
    """reviewer M1：必须真正进入 sys.stdout/stderr is None（capture_output 的 pythonw 管道不是 None）。
    用一个 DETACHED_PROCESS|CREATE_NO_WINDOW 且不重定向 stdio 的 pythonw 包装器：先记录 std 是否为 None，
    再 runpy 运行 run_ui（--ui-info 应 rc0），再调用 main(['--ui-info','--ui-scale','9']) 应 rc2；结果写文件。
    """
    pyw = pathlib.Path(sys.executable).with_name('pythonw.exe')
    assert pyw.exists(), pyw
    sent = tmp_path / 'pyw_sentinel.json'
    wrap = tmp_path / 'pyw_wrap.py'
    wrap.write_text('\n'.join([
        'import sys, pathlib, json, runpy',
        'sent = pathlib.Path(sys.argv[1])',
        "sent.write_text(json.dumps({'out_none': sys.stdout is None, 'err_none': sys.stderr is None}), encoding='utf-8')",
        'sys.path.insert(0, %r)' % str(ROOT),
        "sys.argv = ['run_ui.py', '--ui-info']",
        'rc1 = 0',
        'try:',
        "    runpy.run_path(%r, run_name='__main__')" % str(ROOT / 'run_ui.py'),
        'except SystemExit as e:',
        '    rc1 = e.code',
        "d = json.loads(sent.read_text(encoding='utf-8')); d['rc1'] = rc1",
        'import run_ui',
        "d['rc2'] = run_ui.main(['--ui-info', '--ui-scale', '9'])",
        "sent.write_text(json.dumps(d), encoding='utf-8')",
    ]), encoding='utf-8')
    env = dict(os.environ); env.pop('PYTHONPATH', None)
    flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NO_WINDOW
    proc = subprocess.Popen([str(pyw), '-B', str(wrap), str(sent)], cwd=str(ROOT), env=env,
                            stdin=None, stdout=None, stderr=None, close_fds=True, creationflags=flags)
    assert proc.wait(timeout=30) == 0
    import time
    for _ in range(50):
        if sent.exists(): break
        time.sleep(0.1)
    assert sent.exists(), 'sentinel not written by detached pythonw wrapper'
    d = json.loads(sent.read_text(encoding='utf-8'))
    assert d['out_none'] is True and d['err_none'] is True, d   # 真正触发 None guard
    assert d['rc1'] == 0 and d['rc2'] == 2, d


def test_portable_safety_refuses_arbitrary_replace_and_bad_zip(tmp_path):
    """reviewer M3：--replace 不得删除非本工具目录/仓库/盘符；--zip 不得覆盖任意既有文件；缺镜像 check-only 明确失败。"""
    # 1) 任意非空目录（无 PORTABLE_MANIFEST.json）不能 --replace 删除。
    victim = tmp_path / 'victim'; victim.mkdir(); keep = victim / 'keep.txt'; keep.write_text('precious', encoding='utf-8')
    p = _run_tool('build_portable.py', '--out', str(victim), '--replace', '--repo', str(ROOT))
    assert p.returncode != 0 and '拒绝 --replace' in (p.stdout + p.stderr), (p.returncode, p.stderr[-300:])
    assert keep.read_text(encoding='utf-8') == 'precious'
    # 2) --out 指向仓库根/其父/盘符根：即使 --replace 也拒绝，仓库文件仍在。
    for bad in (str(ROOT), str(ROOT.parent), str(pathlib.Path(ROOT.anchor))):
        q = _run_tool('build_portable.py', '--out', bad, '--replace', '--repo', str(ROOT))
        assert q.returncode != 0 and '拒绝危险 --out' in (q.stdout + q.stderr), (bad, q.returncode)
    assert (ROOT / 'run_ui.py').exists()
    # 3) --zip 指向既有任意文件（无同名工具 manifest）：不覆盖。
    z = tmp_path / 'arbitrary.zip'; z.write_bytes(b'not a package')
    r = _run_tool('build_portable.py', '--out', str(tmp_path / 'new_out'), '--zip', str(z), '--replace', '--repo', str(ROOT))
    assert r.returncode != 0 and '拒绝覆盖' in (r.stdout + r.stderr), (r.returncode, r.stderr[-300:])
    assert z.read_bytes() == b'not a package' and not (tmp_path / 'new_out').exists()
    # 4) --zip 不能在 --out 内（避免自包含递归）。
    r2 = _run_tool('build_portable.py', '--out', str(tmp_path / 'o2'), '--zip', str(tmp_path / 'o2' / 'x.zip'), '--replace', '--repo', str(ROOT))
    assert r2.returncode != 0 and '不能位于 --out' in (r2.stdout + r2.stderr), (r2.returncode, r2.stderr[-300:])
    # 3b) 预检顺序：已有本工具构建目录 + 非法（非本工具）zip 同时给 --replace，必须拒绝且旧构建目录不被删。
    old = tmp_path / 'old_build'; old.mkdir(); (old / 'PORTABLE_MANIFEST.json').write_text('{"schema":"portable-build-v1"}', encoding='utf-8')
    marker = old / 'keep_marker.txt'; marker.write_text('keep', encoding='utf-8')
    badz = tmp_path / 'bad_target.zip'; badz.write_bytes(b'not ours')
    r3 = _run_tool('build_portable.py', '--out', str(old), '--zip', str(badz), '--replace', '--repo', str(ROOT))
    assert r3.returncode != 0 and '拒绝覆盖' in (r3.stdout + r3.stderr), (r3.returncode, r3.stderr[-300:])
    assert marker.exists() and marker.read_text(encoding='utf-8') == 'keep', '非法 zip 预检必须在删除旧构建目录之前'
    # 5) 缺必需 p0_image.bin：check-only 明确报错而非裸 FileNotFoundError。
    fake = tmp_path / 'fake_repo'; fake.mkdir(); (fake / 'run_ui.py').write_text('', encoding='utf-8')
    r3 = _run_tool('build_portable.py', '--check-only', '--repo', str(fake))
    assert r3.returncode != 0 and '缺必需资产' in (r3.stdout + r3.stderr), (r3.returncode, r3.stderr[-300:])
