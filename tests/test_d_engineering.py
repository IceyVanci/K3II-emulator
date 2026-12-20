# -*- coding: utf-8 -*-
"""v35.0 Phase D：工程化工具（doc_guard / collect_receipts / ci_local / release_check / version）。不发布/不联网。"""

import ast
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _run(script, *args, timeout=60):
    env = dict(os.environ); env['PYTHONPATH'] = str(ROOT) + os.pathsep + env.get('PYTHONPATH', '')
    env.setdefault('PYTHONUTF8', '1')
    return subprocess.run([sys.executable, '-B', '-u', str(ROOT / 'tools' / script)] + list(args),
                          cwd=str(ROOT), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)


def test_doc_guard_active_docs_and_placeholder_detection(tmp_path):
    p = _run('doc_guard.py', '--json')
    assert p.returncode == 0, p.stdout[-1500:] + p.stderr[-800:]
    d = json.loads(p.stdout)
    assert d['schema'] == 'doc-guard-v1' and d['ok'] is True and d['hits'] == []
    scanned = [pathlib.Path(x).name for x in d['scanned']]
    assert 'README.md' in scanned and 'CHANGELOG.md' in scanned
    assert any('当前入口-v35.0' in n for n in scanned) and any('最终验收-v35.0' in n for n in scanned)
    assert any('m115_phase_d_engineering.md' in n for n in scanned) and any('m114_phase_a_results.md' in n for n in scanned)
    assert any('m117_post_d_hardening_soak.md' in n for n in scanned)
    bad = tmp_path / 'bad.md'; bad.write_text('status: __PLACEHOLDER__\nreceipt: 待回填\nfinal: FINAL_HEAD\n最终门禁后填入\n收尾时补录\n待本轮提交后填\n', encoding='utf-8')
    q = _run('doc_guard.py', '--json', str(bad))
    assert q.returncode == 1 and json.loads(q.stdout)['ok'] is False
    qh = json.loads(q.stdout)['hits']
    assert {h['kind'] for h in qh} == {'placeholder-token', 'pending-receipt'}
    toks = {h['token'] for h in qh}
    assert '__PLACEHOLDER__' in toks and 'FINAL_HEAD' in toks and '待回填' in toks and any('最终门禁后填入' in t for t in toks) and '补录' in toks and any('待本轮' in t for t in toks), toks
    good = tmp_path / 'good.md'; good.write_text('已完成；见收据。\n已补录；已回填并复核。\n', encoding='utf-8')
    assert _run('doc_guard.py', '--json', str(good)).returncode == 0


def test_collect_receipts_parses_gate_and_clone_synthetic(tmp_path):
    gate = tmp_path / 'gate.txt'; gate.write_text('\n'.join([
        '[sandbox_gate] PYTHONPATH shim + TEMP=x',
        '  [OK  ] pytest 全量                       362.6s',
        '         pytest 摘要：678 passed, 0 skipped, 1 warning in 361.92s (0:06:01)',
        '         pytest AV 噪声（Windows fatal exception: access violation）：149 行',
        '  [OK  ] 严格基线 verify_all                  19.7s',
        '  [OK  ] LV 回归 verify_lv                    10.4s',
        '  [OK  ] 文档一致性 consistency_check            0.8s',
        '四项检查：全部通过，总耗时 393.5 秒',
        '[wrapper] sandbox_gate exit=0 elapsed=393.6s at 2026-12-20 03:29:55',
    ]), encoding='utf-8')
    clone = tmp_path / 'clone.txt'; clone.write_text('\n'.join([
        '== clean-clone v35.0 Phase C4 FINAL @ 2026-12-20 03:30:40 HEAD 70db64a',
        '--- collect (exit 0, 2.6s) ---',
        '678 tests collected in 2.17s',
        '--- focused (exit 0, 18.2s) ---',
        '........................................................................ [ 43%]',   # 真实 clone 日志用双 -q 只留进度点，无摘要行
        '--- fast_gate (exit 0, 30.8s) ---',
        '四项检查：全部通过，总耗时 30.7 秒',
        '--- demo_fast (exit 0, 10.8s) ---',
        'DONE 03:31:45',
    ]), encoding='utf-8')
    p = _run('collect_receipts.py', '--gate', str(gate), '--clone', str(clone), '--json')
    assert p.returncode == 0, p.stderr[-800:]
    d = json.loads(p.stdout); assert d['schema'] == 'receipts-v1'
    g = d['gates'][0]
    assert g['pytest'] == {'passed': 678, 'failed': 0, 'errors': 0, 'skipped': 0, 'warnings': 1, 'seconds': 361.92}
    assert g['av_lines'] == 149 and g['four_items_seconds'] == 393.5
    assert g['timings']['verify_all'] == 19.7 and g['timings']['verify_lv'] == 10.4 and g['timings']['consistency'] == 0.8
    assert g['wrapper'] == {'exit': 0, 'elapsed_s': 393.6, 'at': '2026-12-20 03:29:55'}
    c = d['clones'][0]
    assert c['clone']['head'] == '70db64a' and c['collect'] == {'count': 678, 'seconds': 2.17}
    assert c['steps']['focused'] == {'exit': 0, 'seconds': 18.2} and 'pytest' not in c, '真实 clone 日志无摘要行时不得篡造 pytest 计数'
    # 失败/错误摘要必须保留，不能被当作干净 passed；多摘要取最后一个。
    bad = tmp_path / 'bad.txt'; bad.write_text('1 failed, 677 passed, 0 skipped, 1 warning in 10.50s\n', encoding='utf-8')
    q0 = _run('collect_receipts.py', '--gate', str(bad), '--clone', str(clone), '--json')
    gb = json.loads(q0.stdout)['gates'][0]['pytest']
    assert gb['failed'] == 1 and gb['passed'] == 677 and gb['errors'] == 0 and gb['warnings'] == 1, gb
    multi = tmp_path / 'multi.txt'; multi.write_text('1 failed, 677 passed, 0 skipped in 10.50s\n2 errors, 680 passed, 1 skipped, 2 warnings in 22.25s\n', encoding='utf-8')
    q1 = _run('collect_receipts.py', '--gate', str(multi), '--clone', str(clone), '--json')
    gm = json.loads(q1.stdout)['gates'][0]['pytest']
    assert (gm['passed'], gm['errors'], gm['skipped'], gm['warnings'], gm['seconds']) == (680, 2, 1, 2, 22.25), gm
    # 缺失日志：必须显式 missing 且退出非 0（不静默当成功）。
    qm = _run('collect_receipts.py', '--gate', str(tmp_path / 'nope.txt'), '--clone', str(clone), '--json')
    assert qm.returncode == 2 and json.loads(qm.stdout)['missing'], qm.returncode
    # UTF-16 gate log（PowerShell 重定向）也能读
    g16 = tmp_path / 'g16.txt'; g16.write_bytes('999 passed, 0 skipped in 12.5s\n'.encode('utf-16'))
    q = _run('collect_receipts.py', '--gate', str(g16), '--clone', str(clone), '--json')
    assert json.loads(q.stdout)['gates'][0]['pytest']['passed'] == 999


def test_ci_local_lists_and_docs_layer_runs():
    for layer in ('docs', 'fast', 'full'):
        p = _run('ci_local.py', '--layer', layer, '--dry-run', '--json')
        assert p.returncode == 0
        d = json.loads(p.stdout); assert d['dry_run'] is True and d['layer'] == layer
        names = [s['name'] for s in d['steps']]
        for req in ('doc_guard', 'consistency', 'doc_audit'):
            assert req in names
        if layer == 'fast': assert 'pytest_focused' in names and 'pytest_full' not in names
        if layer == 'full':
            for req in ('pytest_full', 'verify_all', 'verify_lv', 'verify_evening', 'selfcheck', 'demo_fast'): assert req in names
    q = _run('ci_local.py', '--layer', 'docs', '--json', timeout=90)
    assert q.returncode == 0, q.stdout[-1500:] + q.stderr[-800:]
    d = json.loads(q.stdout); assert d['ok'] is True and [s['name'] for s in d['steps']] == ['doc_guard', 'consistency', 'doc_audit']
    assert all(s['rc'] == 0 for s in d['steps'])


def test_version_metadata_and_changelog_consistent():
    import k3ii
    assert k3ii.__version__ == '35.0.0'
    assert (ROOT / 'VERSION').read_text(encoding='utf-8').strip() == '35.0.0'
    ch = (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8')
    assert '## [35.0.0]' in ch and '未发布' in ch and 'Phase B' in ch and 'Phase A' in ch and 'Phase C' in ch
    # 版本语义：Phase A/B/C1/C2/C3/C4/D 的不可变前提高层摘要均在变更日志
    for token in ('m108', 'm110', 'm111', 'm112', 'm113', 'm114', 'm115', '未公开', '未签名'):
        assert token in ch, token


def test_release_check_schema_safety_and_optional_artifact(tmp_path):
    p = _run('release_check.py', '--json', '--allow-dirty', timeout=90)
    assert p.returncode == 0, p.stderr[-1000:] + p.stdout[-500:]
    d = json.loads(p.stdout)
    assert d['schema'] == 'release-readiness-v35' and d['version'] == '35.0.0' and d['ok'] is True, d['blockers']
    ids = {c['id']: c for c in d['checks']}
    for key in ('version', 'required_docs', 'doc_guard', 'test_count_docs', 'immutable_assets', 'git_clean', 'tracked_artifacts_safe', 'portable_zip_manifest'):
        assert key in ids, key
    assert ids['immutable_assets']['status'] == 'pass'
    assert ids['test_count_docs']['status'] == 'pass'
    assert ids['version']['status'] == 'pass'
    # 可选便携 artifact：伪造 zip+manifest（sha 不匹配）必须让该检查 fail，不静默通过
    z = tmp_path / 'fake.zip'; z.write_bytes(b'fake')
    mf = pathlib.Path(str(z) + '.manifest.json')
    mf.write_text(json.dumps({'schema': 'portable-build-v1', 'verify_ok': True, 'zip': {'bytes': 4, 'sha256': '0' * 64}}), encoding='utf-8')
    q = _run('release_check.py', '--json', '--allow-dirty', '--portable-zip', str(z), timeout=90)
    qd = json.loads(q.stdout); zc = {c['id']: c for c in qd['checks']}['portable_zip_manifest']
    assert zc['status'] == 'fail' and qd['ok'] is False and 'portable_zip_manifest' in qd['blockers']
    # 即使 zip 的 bytes/sha 与 manifest 相符，条目数不符也必须 fail（不盲信 verify_ok）。
    z2 = tmp_path / 'fake2.zip'
    with zipfile.ZipFile(z2, 'w') as zf: zf.writestr('a.txt', 'x')
    b2 = z2.read_bytes(); mf2 = pathlib.Path(str(z2) + '.manifest.json')
    mf2.write_text(json.dumps({'schema': 'portable-build-v1', 'verify_ok': True, 'zip': {'bytes': len(b2), 'sha256': hashlib.sha256(b2).hexdigest(), 'files': 999}}), encoding='utf-8')
    r2 = _run('release_check.py', '--json', '--allow-dirty', '--portable-zip', str(z2), timeout=90)
    r2d = json.loads(r2.stdout); z2c = {c['id']: c for c in r2d['checks']}['portable_zip_manifest']
    assert z2c['status'] == 'fail' and z2c['detail']['entries'] == 1 and z2c['detail']['manifest_entries'] == 999, z2c


def test_d_tools_are_offline_and_do_not_publish():
    forbidden_imports = {'requests', 'urllib', 'http', 'socket', 'ftplib', 'smtplib', 'paramiko'}
    for name in ('doc_guard.py', 'collect_receipts.py', 'ci_local.py', 'release_check.py', 'build_portable.py', 'ui_soak.py'):
        src = (ROOT / 'tools' / name).read_text(encoding='utf-8')
        tree = ast.parse(src)
        mods = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import): mods.update(a.name.split('.')[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom): mods.add((node.module or '').split('.')[0])
        assert not (mods & forbidden_imports), (name, mods & forbidden_imports)
        for forbidden in ('git push', 'git tag', 'twine upload', 'gh release', 'Invoke-WebRequest', 'curl '):
            assert forbidden not in src, (name, forbidden)
