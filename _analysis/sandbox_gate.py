# -*- coding: utf-8 -*-
r"""本会话（DSH workspace-write 沙箱）里的全量门禁启动器 —— m48 入库（2026-12-17）。

用法:
    & $PY -u _analysis\sandbox_gate.py            # 等价于 check_all.py（不 --fast，全量）
    & $PY -u _analysis\sandbox_gate.py --fast     # 透传参数

它做两件事（都只是本机沙箱的环境适配，不改项目源码/测试）:
  1) PYTHONPATH 前置 _analysis/sandbox_shim（sitecustomize.py: os.mkdir 显式 mode→0o777，
     绕过「0o700 目录本进程也读不了」的沙箱行为 → pytest tmp_path 可用；见 m46 报告 §1）；
  2) TEMP/TMP 指到工作区内的 _analysis/refs/pytest_tmp_gate（沙箱里更稳）。
然后原样调用 _analysis/check_all.py 并把参数传过去。

没有这个垫片时，本会话直接跑全量 pytest 会 24 errors（tmp_path PermissionError）——
不是仓库缺陷；若会话是 full access / 普通机器，直接 & $PY _analysis\check_all.py 即可。
"""
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHIM = ROOT / "_analysis" / "sandbox_shim"
TMP = ROOT / "_analysis" / "refs" / "pytest_tmp_gate"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not (SHIM / "sitecustomize.py").exists():
        print("缺少沙箱垫片 %s" % (SHIM / "sitecustomize.py"))
        return 2
    TMP.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    old = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(SHIM) + (os.pathsep + old if old else "")
    env["TEMP"] = str(TMP)
    env["TMP"] = str(TMP)
    env.setdefault("PYTHONUTF8", "1")
    cmd = [sys.executable, "-u", str(ROOT / "_analysis" / "check_all.py")] + argv
    print("[sandbox_gate] PYTHONPATH shim + TEMP=%s" % TMP, flush=True)
    return subprocess.call(cmd, cwd=str(ROOT), env=env)


if __name__ == "__main__":
    raise SystemExit(main())