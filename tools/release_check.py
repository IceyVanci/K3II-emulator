#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""v35.0 Phase D：发布前只读检查/证据生成（不发布、不打 tag、不上传、不签名）。

检查：版本一致性(VERSION/k3ii.__version__/CHANGELOG)、测试 collect 与当前有效文档数字对齐、必需文档存在、
doc_guard 无占位、p0_image/boot.k3s 不可变资产 sha256、git 干净与分支、git 跟踪不含固件/字体/zip、
可选便携 zip 与 manifest 校验。输出 JSON 或文本；--strict 在有 blocker 时退出 1；--write-report 可写本地证据。
"""
import argparse, hashlib, importlib.util, json, os, pathlib, re, subprocess, sys, zipfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
EXPECTED_ASSETS = {
    '_analysis/p0_image.bin': ('1b87bf35b290e4b4e8910beb4055c34f97504b65e249ad65e5ccc0402bd14cfc', 16838656),
    '_checkpoints/boot.k3s': ('9bbf202b4ada8b9de6e26d971cb0f7a753e86a836b875808598cdd81b16add42', 859973),
}
REQUIRED_DOCS = [
    'README.md', 'CHANGELOG.md', 'VERSION',
    'docs/PENTAX-K3II-当前入口-v35.0-2026-12-20.md', 'docs/PENTAX-K3II-收口-v35.0-2026-12-20.md',
    'docs/PENTAX-K3II-最终验收-v35.0-2026-12-20.md', 'docs/PENTAX-K3II-自主推进-v35.0-2026-12-20.md',
    'docs/PENTAX-K3II-发布前清单-v35.0-2026-12-20.md', 'docs/PENTAX-K3II-文档索引-v35.0-2026-12-20.md',
    '_analysis/m108_v35_menu_p2.md', '_analysis/m110_v35_c1_viewport.md', '_analysis/m111_v35_c2_responsive.md',
    '_analysis/m112_c3_real_input.md', '_analysis/m113_v35_c4_package_soak.md', '_analysis/m114_phase_a_results.md', '_analysis/m115_phase_d_engineering.md',
    '_analysis/m110_review_v35_c1.md', '_analysis/m111_review_v35_c2.md', '_analysis/m113_review_v35_c4.md',
]

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1048576), b''): h.update(b)
    return h.hexdigest()

def run(cmd, timeout=120):
    env = dict(os.environ); env['PYTHONUTF8'] = '1'; env.setdefault('PYTHONPATH', str(ROOT))
    p = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    return p.returncode, p.stdout, p.stderr

def collect_count():
    rc, out, err = run([sys.executable, '-B', '-m', 'pytest', '--collect-only', '-q', '-o', 'addopts=', '-p', 'no:cacheprovider'], timeout=60)
    m = re.search(r'(\d+)\s+tests collected', out + err)
    return (int(m.group(1)) if m else None), rc

def check_doc_counts(count):
    entry = (ROOT / 'docs/PENTAX-K3II-当前入口-v35.0-2026-12-20.md').read_text(encoding='utf-8')
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    m1 = re.search(r'当前测试 \*\*(\d+) 项\*\*', entry)
    m2 = re.search(r'\*\*(\d+) 项\*\*全绿', readme)
    e = int(m1.group(1)) if m1 else None; r = int(m2.group(1)) if m2 else None
    return {'entry': e, 'readme': r, 'collect': count, 'ok': bool(e == r == count and count is not None)}

def main(argv=None):
    ap = argparse.ArgumentParser(description='v35 Phase D release readiness check (no publish)')
    ap.add_argument('--allow-dirty', action='store_true')
    ap.add_argument('--strict', action='store_true')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--portable-zip', default=None)
    ap.add_argument('--write-report', default=None)
    a = ap.parse_args(argv)
    checks = []
    def add(cid, ok, detail, warn=False, skip=False):
        status = 'skip' if skip else ('pass' if ok else ('warn' if warn else 'fail'))
        checks.append({'id': cid, 'status': status, 'detail': detail})
    # version
    ver_file = (ROOT / 'VERSION').read_text(encoding='utf-8').strip() if (ROOT / 'VERSION').exists() else None
    init_src = (ROOT / 'k3ii/__init__.py').read_text(encoding='utf-8') if (ROOT / 'k3ii/__init__.py').exists() else ''
    mv = re.search(r'__version__\s*=\s*["\']([^"\']+)', init_src)
    pkg = mv.group(1) if mv else None
    ch = (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8') if (ROOT / 'CHANGELOG.md').exists() else ''
    mch = re.search(r'^## \[([^\]]+)\]', ch, re.M)
    chv = mch.group(1) if mch else None
    add('version', ver_file == pkg == chv == '35.0.0', {'VERSION': ver_file, 'k3ii.__version__': pkg, 'CHANGELOG': chv})
    # docs presence
    missing = [p for p in REQUIRED_DOCS if not (ROOT / p).is_file()]
    add('required_docs', not missing, {'missing': missing, 'count': len(REQUIRED_DOCS)})
    # doc_guard
    rc, out, err = run([sys.executable, '-B', 'tools/doc_guard.py', '--json'], timeout=30)
    try: dg = json.loads(out); dgok = bool(dg.get('ok')) and rc == 0
    except Exception: dg = {}; dgok = False
    add('doc_guard', dgok, {'hits': dg.get('hits', []), 'scanned': len(dg.get('scanned', []))})
    # collect vs docs
    count, crc = collect_count()
    dc = check_doc_counts(count); dc['pytest_collect_rc'] = crc; add('test_count_docs', bool(dc['ok']) and crc == 0, dc)
    # assets
    assets = {}; aok = True
    for rel, (sha, size) in EXPECTED_ASSETS.items():
        p = ROOT / rel
        if not p.exists():
            present = False; actual = None; sz = None
            if '_checkpoints/' in rel:
                assets[rel] = {'present': False, 'optional': True, 'expected_sha256': sha, 'expected_size': size}
                continue
            aok = False
        else:
            present = True; sz = p.stat().st_size; actual = sha256(p); aok = aok and (actual == sha and sz == size)
        assets[rel] = {'present': present, 'size': sz, 'sha256': actual, 'expected_sha256': sha, 'expected_size': size, 'match': bool(present and actual == sha and sz == size)}
    add('immutable_assets', aok, assets)
    # git clean / branch / tracked safety（clean-clone 解包目录不是 git 仓库时跳过 git 项，不误报）
    rcg, outg, _ = run(['git', 'rev-parse', '--is-inside-work-tree'], timeout=30)
    is_git = (rcg == 0 and outg.strip().lower() == 'true')
    if not is_git:
        add('git_clean', True, {'skipped': 'not a git worktree (clean-clone/export)'}, skip=True)
        add('tracked_artifacts_safe', True, {'skipped': 'not a git worktree (clean-clone/export)'}, skip=True)
        head = '(no git worktree)'; branch = '(clean-clone/export)'
    else:
        rc, out, err = run(['git', 'status', '--porcelain'], timeout=30)
        dirty = [ln for ln in out.splitlines() if ln.strip()]
        add('git_clean', not dirty, {'dirty_count': len(dirty), 'dirty_sample': dirty[:6], 'allow_dirty': bool(a.allow_dirty)},
            warn=(bool(dirty) and a.allow_dirty))
        rc, out, err = run(['git', 'ls-files'], timeout=30)
        tracked = out.splitlines()
        bad_tracked = [p for p in tracked if p.lower().endswith(('.ttf', '.ttc', '.otf', '.zip', '.k3s', '.dmp')) or p in ('_analysis/p0_image.bin',)]
        add('tracked_artifacts_safe', not bad_tracked, {'violations': bad_tracked[:10], 'tracked_count': len(tracked)})
        rc, head, err = run(['git', 'rev-parse', '--short', 'HEAD'], timeout=30)
        rc2, branch, err2 = run(['git', 'rev-parse', '--abbrev-ref', 'HEAD'], timeout=30)
    # portable zip optional
    if a.portable_zip:
        zp = pathlib.Path(a.portable_zip).resolve(); mf = pathlib.Path(str(zp) + '.manifest.json')
        pok = False; det = {'path': str(zp)}
        if zp.is_file() and mf.is_file():
            try:
                doc = json.loads(mf.read_text(encoding='utf-8')); z = doc.get('zip') or {}
                det.update({'bytes': zp.stat().st_size, 'sha256': sha256(zp), 'manifest_bytes': z.get('bytes'), 'manifest_sha256': z.get('sha256')})
                with zipfile.ZipFile(zp) as zf:
                    names = zf.namelist(); testzip = zf.testzip()
                det.update({'entries': len(names), 'manifest_entries': z.get('files'), 'testzip_bad': testzip})
                pok = bool(doc.get('verify_ok') and z.get('bytes') == det['bytes'] and z.get('sha256') == det['sha256']
                           and z.get('files') == len(names) and len(names) > 0 and testzip is None)
            except Exception as exc: det['error'] = repr(exc)
        else: det['error'] = 'zip or sibling .manifest.json missing'
        add('portable_zip_manifest', pok, det)
    else:
        add('portable_zip_manifest', False, {'skipped': '未指定 --portable-zip；本地产物 ignored，不阻断纯源码 RC 检查'}, skip=True)
    blockers = [c['id'] for c in checks if c['status'] == 'fail']
    warnings = [c['id'] for c in checks if c['status'] == 'warn']
    doc = {'schema': 'release-readiness-v35', 'ok': not blockers, 'blockers': blockers, 'warnings': warnings,
           'version': '35.0.0', 'head': head.strip(), 'branch': branch.strip(), 'checks': checks,
           'note': '只读检查；不发布/不上传/不打 tag/不签名；C3 真实输入未验、便携未在无 Python 干净机/非 Windows 验证仍是有意保留的发布限制。'}
    if a.write_report:
        pathlib.Path(a.write_report).write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding='utf-8')
    if a.json: print(json.dumps(doc, ensure_ascii=False, indent=2))
    else:
        print('release_check: %s；HEAD %s (%s)；blockers=%r warnings=%r' % ('READY(evidence only, not released)' if doc['ok'] else 'NOT READY', doc['head'], doc['branch'], blockers, warnings))
        for c in checks: print('  [%-4s] %-24s %s' % (c['status'], c['id'], json.dumps(c['detail'], ensure_ascii=False)[:220]))
    return (0 if doc['ok'] else 1) if a.strict else 0

if __name__ == '__main__':
    raise SystemExit(main())
