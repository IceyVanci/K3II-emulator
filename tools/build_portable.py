#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""v35 C4 便携构建评估脚本（不发布）：离线完整 CPython+Tk 目录 + zip（非 PyInstaller、非 embeddable）。

从本机已安装 Python 3.13 复制最小运行期闭包：
  * 解释器/DLL/vcruntime + DLLs + tcl + Lib（排除 test/idlelib/ensurepip/venv/... 及 site-packages 其余包）；
  * Lib/site-packages 仅 unicorn + Pillow(PIL) 及 dist-info；
  * 项目 run_ui.py/run_demo.py/k3ii/ + _analysis/p0_image.bin（必需）+ 可选 _checkpoints/boot.k3s；
  * 不含 Windows 字体（许可；系统字体缺失时既有回退），不含 docs/tests/_analysis refs。

用法:
  python tools/build_portable.py --check-only
  python tools/build_portable.py --out _analysis/refs/portable_v35/PENTAX-K3II-v35.0-portable --zip _analysis/refs/portable_v35/PENTAX-K3II-v35.0-portable.zip --verify
zip 为盗版/发布物未签名、未上传；只证明本机离线目录可独立启动 --ui-info/--selfcheck/UI。
"""
import argparse, hashlib, importlib.metadata, importlib.util, json, os, pathlib, shutil, subprocess, sys, zipfile
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
STDLIB_EXCLUDE = {'site-packages', 'test', 'idlelib', 'turtledemo', 'ensurepip', 'venv', 'lib2to3', 'pydoc_data'}
ROOT_FILES = ['python.exe', 'pythonw.exe', 'python313.dll', 'python3.dll', 'vcruntime140.dll', 'vcruntime140_1.dll', 'LICENSE.txt']
DEPS = ['unicorn', 'unicorn-2.1.4.dist-info', 'PIL', 'pillow-12.1.1.dist-info']


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def _dir_stats(*dirs):
    files = 0; size = 0
    for d in dirs:
        if d.is_file():
            files += 1; size += d.stat().st_size
        elif d.is_dir():
            for p in d.rglob('*'):
                if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc':
                    files += 1; size += p.stat().st_size
    return files, size


def plan_groups(python_prefix, repo, include_checkpoint=True):
    pp = pathlib.Path(python_prefix); repo = pathlib.Path(repo); sp = pp / 'Lib' / 'site-packages'
    groups = []
    def add(name, srcs, optional=False, note=''):
        existing = [pathlib.Path(s) for s in srcs if pathlib.Path(s).exists()]
        missing = [str(s) for s in srcs if not pathlib.Path(s).exists()]
        f, b = _dir_stats(*existing)
        groups.append({'name': name, 'files': f, 'bytes': b, 'sources': [str(p) for p in existing],
                       'missing': missing, 'optional': optional, 'note': note})
    add('python_launcher', [pp / n for n in ROOT_FILES])
    add('python_dlls', [pp / 'DLLs'], note='Tcl/Tk/OpenSSL/sqlite 等扩展与 DLL')
    add('python_tcl', [pp / 'tcl'])
    # Lib 顶层文件 + 子目录（排除 tests/idle 等）
    lib = pp / 'Lib'
    lib_sources = [p for p in lib.iterdir() if p.is_file() and p.suffix == '.py']
    lib_sources += [p for p in lib.iterdir() if p.is_dir() and p.name not in STDLIB_EXCLUDE]
    add('python_stdlib', lib_sources, note='排除 site-packages/test/idlelib/turtledemo/ensurepip/venv/lib2to3/pydoc_data')
    add('runtime_third_party', [sp / n for n in DEPS], note='PIL 15.1MiB + unicorn 57.4MiB + dist-info')
    add('project_code', [repo / 'run_ui.py', repo / 'run_demo.py', repo / 'k3ii', repo / 'tools'])
    add('asset_image_required', [repo / '_analysis' / 'p0_image.bin'], note='必需：run_ui/session 缺则 exit2/SessionError')
    add('asset_checkpoint_optional', [repo / '_checkpoints' / 'boot.k3s'], optional=True, note='可选：缺失走 cold 启动')
    total_files = sum(g['files'] for g in groups); total_bytes = sum(g['bytes'] for g in groups)
    return {'groups': groups, 'total_files': total_files, 'total_bytes': total_bytes,
            'python_version': sys.version.split()[0], 'python_prefix': str(pp),
            'assets': {'p0_image_bin': {'size': (repo / '_analysis' / 'p0_image.bin').stat().st_size},
                       'boot_k3s_included': include_checkpoint and (repo / '_checkpoints' / 'boot.k3s').exists()},
            'fonts_included': False, 'pyinstaller_available': bool(importlib.util.find_spec('PyInstaller'))}


def _license_for(dist_prefix):
    for p in (pathlib.Path(sys.base_prefix) / 'Lib' / 'site-packages').glob(dist_prefix + '*.dist-info/METADATA'):
        try:
            for line in p.read_text(encoding='utf-8', errors='replace').splitlines():
                if line.lower().startswith(('license:', 'license-expression:', 'requires-python:')):
                    yield line.strip()
        except OSError: pass


def copy_tree(src, dst, skip_names=()):
    src = pathlib.Path(src); dst = pathlib.Path(dst)
    if src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src, dst); return
    for p in src.rglob('*'):
        rel = p.relative_to(src)
        if '__pycache__' in rel.parts or p.suffix == '.pyc': continue
        if any(part in skip_names for part in rel.parts): continue
        target = dst / rel
        if p.is_dir(): target.mkdir(parents=True, exist_ok=True)
        elif p.is_file():
            target.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, target)


def build(out, zip_path, python_prefix, repo, include_checkpoint=True, replace=False, verify=False):
    out = pathlib.Path(out).resolve(); zip_path = pathlib.Path(zip_path).resolve() if zip_path else None
    if out.exists():
        if not replace: raise SystemExit('目标已存在（显式 --replace 才覆盖）: %s' % out)
        if out == repo or out == pathlib.Path(repo).anchor: raise SystemExit('拒绝覆盖危险路径')
        shutil.rmtree(out)
    out.mkdir(parents=True)
    pp = pathlib.Path(python_prefix); plan = plan_groups(pp, pathlib.Path(repo), include_checkpoint)
    for n in ROOT_FILES:
        src = pp / n
        if src.exists(): copy_tree(src, out / n)
    copy_tree(pp / 'DLLs', out / 'DLLs')
    copy_tree(pp / 'tcl', out / 'tcl')
    for p in (pp / 'Lib').iterdir():
        if p.is_file() and p.suffix == '.py': copy_tree(p, out / 'Lib' / p.name)
        elif p.is_dir() and p.name not in STDLIB_EXCLUDE: copy_tree(p, out / 'Lib' / p.name)
    for n in DEPS: copy_tree(pp / 'Lib' / 'site-packages' / n, out / 'Lib' / 'site-packages' / n)
    for n in ('run_ui.py', 'run_demo.py'): copy_tree(pathlib.Path(repo) / n, out / n)
    copy_tree(pathlib.Path(repo) / 'k3ii', out / 'k3ii')
    if (pathlib.Path(repo) / 'tools').is_dir():
        copy_tree(pathlib.Path(repo) / 'tools', out / 'tools')   # 工具脚本（便携包自检/说明用；不含测试/refs）
    for n in ('p0_image.bin',):
        src = pathlib.Path(repo) / '_analysis' / n
        if not src.exists(): raise SystemExit('缺必需资产: %s' % src)
        (out / '_analysis').mkdir(exist_ok=True); copy_tree(src, out / '_analysis' / n)
    (out / '_checkpoints').mkdir(exist_ok=True)
    if include_checkpoint and (pathlib.Path(repo) / '_checkpoints' / 'boot.k3s').exists():
        copy_tree(pathlib.Path(repo) / '_checkpoints' / 'boot.k3s', out / '_checkpoints' / 'boot.k3s')
    launcher = [
        '@echo off',
        'rem PENTAX K-3 II 固件模拟器便携目录（v35.0 评估构建，不发布/未签名）',
        'setlocal',
        'cd /d "%~dp0"',
        'set PYTHONDONTWRITEBYTECODE=1',
        'if "%~1"=="" (start "" "%~dp0pythonw.exe" -B run_ui.py --realscreen) else ("%~dp0python.exe" -B run_ui.py %*)',
        'endlocal',
    ]
    (out / 'run_portable.bat').write_text('\r\n'.join(launcher) + '\r\n', encoding='utf-8')
    readme = [
        'PENTAX K-3 II 固件模拟器 · v35.0 便携评估目录（2026-12-20，未发布/未签名）',
        '',
        '直接运行（控制台）：python.exe -B run_ui.py --realscreen',
        '双击/无控制台：run_portable.bat（pythonw.exe；stdout 为空需 run_ui 有 None guard，C4 已加）',
        '诊断：python.exe -B run_ui.py --ui-info；自检：python.exe -B run_ui.py --selfcheck（不建窗）',
        '',
        '内容：完整 CPython 运行时（非 embeddable）+ Tcl/Tk + unicorn 2.1.4 + Pillow 12.1.1 + 项目代码。',
        '资产：_analysis/p0_image.bin 必需（16.8MB）；_checkpoints/boot.k3s 可选（缺失→cold 状态面板）。',
        '不含 Windows 字体（系统字体缺失时使用既有回退）；不含 docs/tests/_analysis refs/旧检查点。',
        '许可：CPython(PSF)/Tcl-Tk/unicorn/Pillow 各自许可随其 dist-info/LICENSE 文件；本包不分发 Windows 字体。',
        '边界：仅 Windows x64 本机验证；不发布/不上传/未签名；无 PyInstaller/exe 单文件。',
    ]
    (out / 'PORTABLE_README.txt').write_text('\n'.join(readme) + '\n', encoding='utf-8')
    # 实际拷贝后的统计与清单
    copied_files = sum(1 for p in out.rglob('*') if p.is_file())
    copied_bytes = sum(p.stat().st_size for p in out.rglob('*') if p.is_file())
    manifest = {'schema': 'portable-build-v1', 'created_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                'python': sys.version, 'platform': sys.platform, 'machine': os.environ.get('PROCESSOR_ARCHITECTURE'),
                'method': 'offline complete CPython+Tk directory+zip (NOT PyInstaller; NOT embeddable zip)',
                'groups': plan['groups'], 'plan_total_files': plan['total_files'], 'plan_total_bytes': plan['total_bytes'],
                'actual_files_before_manifest': copied_files, 'actual_bytes_before_manifest': copied_bytes,
                'assets': plan['assets'], 'fonts_included': False, 'pyinstaller_available': plan['pyinstaller_available'],
                'licenses_metadata': {n: list(_license_for(n.split('-')[0] + '-')) for n in ('unicorn', 'Pillow')},
                'omitted': ['Windows fonts (licensing)', 'PyInstaller/single-file exe (not installed; not used)',
                            'stdlib test/idlelib/turtledemo/ensurepip/venv/lib2to3/pydoc_data, most site-packages',
                            'repo docs/tests/_analysis refs/_ghidra/_research', 'extra checkpoints beyond boot.k3s'],
                'verified_commands': []}
    if verify:
        env = dict(os.environ); env.pop('PYTHONPATH', None); env['PYTHONDONTWRITEBYTECODE'] = '1'
        pyx = str(out / 'python.exe')
        def run(cmd, timeout=60):
            p = subprocess.run(cmd, cwd=str(out), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
            return {'cmd': cmd, 'rc': p.returncode, 'stdout_tail': p.stdout[-1500:], 'stderr_tail': p.stderr[-800:]}
        v = run([pyx, '-B', '-c', 'import sys, unicorn, PIL, tkinter; print(sys.executable); print(sys.prefix); print(unicorn.__version__, PIL.__version__)'])
        vi = run([pyx, '-B', 'run_ui.py', '--ui-info'])
        manifest['verified_commands'] = [v, vi]
        manifest['verify_ok'] = bool(v['rc'] == 0 and vi['rc'] == 0 and '2.1.4 12.1.1' in v['stdout_tail']
                                     and 'ui-viewport-v1' in vi['stdout_tail'])
        if not manifest['verify_ok']: raise SystemExit('便携运行时自验失败: %r' % ([v, vi],))
    manifest['actual_files'] = copied_files + 1   # + PORTABLE_MANIFEST.json 自身
    (out / 'PORTABLE_MANIFEST.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    zip_info = None
    if zip_path:
        zip_path.parent.mkdir(parents=True, exist_ok=True)
        if zip_path.exists(): zip_path.unlink()
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for p in sorted(out.rglob('*')):
                if p.is_file(): z.write(p, pathlib.Path(out.name) / p.relative_to(out))
        zip_info = {'path': str(zip_path), 'bytes': zip_path.stat().st_size, 'sha256': sha256_file(zip_path),
                    'files': sum(1 for p in out.rglob('*') if p.is_file())}
        (pathlib.Path(str(zip_path) + '.manifest.json')).write_text(json.dumps({**manifest, 'zip': zip_info}, ensure_ascii=False, indent=2), encoding='utf-8')
    return {'out': str(out), 'zip': zip_info, 'manifest_actual_files_before': copied_files,
            'manifest_actual_bytes_before': copied_bytes, 'verify_ok': manifest.get('verify_ok')}


def main(argv=None):
    ap = argparse.ArgumentParser(description='v35 C4 便携目录构建评估（不发布）')
    ap.add_argument('--out', default=None)
    ap.add_argument('--zip', default=None)
    ap.add_argument('--python-prefix', default=sys.base_prefix)
    ap.add_argument('--repo', default=str(ROOT))
    ap.add_argument('--check-only', action='store_true')
    ap.add_argument('--no-checkpoint', action='store_true')
    ap.add_argument('--replace', action='store_true')
    ap.add_argument('--verify', action='store_true')
    args = ap.parse_args(argv)
    plan = plan_groups(args.python_prefix, args.repo, not args.no_checkpoint)
    if args.check_only:
        print(json.dumps({'check_only': True, 'plan': plan}, ensure_ascii=False, indent=2)); return 0
    if not args.out: ap.error('需要 --out 或 --check-only')
    res = build(args.out, args.zip, args.python_prefix, args.repo, not args.no_checkpoint, args.replace, args.verify)
    print(json.dumps(res, ensure_ascii=False, indent=2)); return 0


if __name__ == '__main__':
    raise SystemExit(main())
