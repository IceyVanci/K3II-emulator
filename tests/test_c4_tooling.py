# -*- coding: utf-8 -*-
"""v35.0 Phase C4：工具脚本自检（soak 合成/干跑、便携计划、pythonw 无控制台入口）。不启动可见 UI 长稳；真实 30/90/300s 见 m113 与 _analysis/ui_soak_*。"""

import importlib.util
import json
import os
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _run_tool(script, *args, timeout=30):
    env = dict(os.environ); env['PYTHONPATH'] = str(ROOT) + os.pathsep + env.get('PYTHONPATH', '')
    env.setdefault('PYTHONUTF8', '1')
    return subprocess.run([sys.executable, '-B', '-u', str(ROOT / 'tools' / script)] + list(args),
                          cwd=str(ROOT), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)


def test_soak_self_test_and_dry_run():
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


def test_soak_summarize_failure_paths_and_csv_contract(tmp_path):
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
    bad3 = mod.summarize(good, work, args, {'auto_updates': 0, 'auto_update_samples': 0, 'frames': {}})
    assert not bad3['pass'] and any('auto frame writes not sustained' in r for r in bad3['fail_reasons'])
    dead = [good[0], sample(5, False, 8, 8, 1.5, 100) | {'windows': []}]
    bad4 = mod.summarize(dead, work, args, {'auto_updates': 10, 'auto_update_samples': 2, 'frames': {}})
    assert not bad4['pass'] and bad4['fail_reasons']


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
    assert plan['fonts_included'] is False and plan['pyinstaller_available'] is False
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
def test_run_ui_pythonw_no_console_stdout_none_guard():
    pyw = pathlib.Path(sys.executable).with_name('pythonw.exe')
    assert pyw.exists(), pyw
    env = dict(os.environ); env.pop('PYTHONPATH', None)
    p = subprocess.run([str(pyw), '-B', 'run_ui.py', '--ui-info'], cwd=str(ROOT), env=env,
                       capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
    assert p.returncode == 0, (p.returncode, p.stderr[-800:])
    assert 'Traceback' not in (p.stderr or '') and 'AttributeError' not in (p.stderr or '')
    ps = subprocess.run([str(pyw), '-B', 'run_ui.py', '--ui-info', '--ui-scale', '9'], cwd=str(ROOT), env=env,
                        capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
    assert ps.returncode == 2, (ps.returncode, ps.stderr[-800:])
