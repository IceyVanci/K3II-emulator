# -*- coding: utf-8 -*-
"""一条命令跑完四项检查（CI smoke 的本地版）。

为什么要有它（采纳 2026-12-04 外部审计第 3 条：CI 无 smoke）
    以前改完代码要手工敲四条命令，漏一条就可能把不一致带进去。这个脚本把四条串起来，
    最后只打一行结论 + 退出码，适合直接给 CI 用。

四项 = 单元测试 + 严格基线 + LV 回归 + 文档一致性。

用法：
    & $PY -u _analysis/check_all.py            # 全跑
    & $PY -u _analysis/check_all.py --fast     # 跳过 pytest（约 4 分钟），只跑另外三项
"""
import argparse
import os
import pathlib
import re
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
os.chdir(ROOT)

CHECKS = [
    ("pytest 全量", [sys.executable, "-m", "pytest", "tests", "-q", "-o", "addopts="], False),
    ("严格基线 verify_all", [sys.executable, "-u", "_analysis/verify_all.py"], True),
    ("LV 回归 verify_lv", [sys.executable, "-u", "_analysis/verify_lv.py"], True),
    ("文档一致性 consistency_check", [sys.executable, "-u", "_analysis/consistency_check.py"], True),
]


def count_av_noise(text: str) -> int:
    """pytest + faulthandler 的 first-chance AV 报告行数（m67：成功时也要可见）。"""
    return (text or "").count("Windows fatal exception: access violation")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="四项检查一次跑完")
    ap.add_argument("--fast", action="store_true", help="跳过 pytest（约 4 分钟）")
    ap.add_argument("--quiet", action="store_true", help="只打结论，不打各自的输出")
    args = ap.parse_args(argv)

    results = []
    t_all = time.time()
    for name, cmd, _fast_ok in CHECKS:
        if args.fast and name.startswith("pytest"):
            results.append((name, None, 0.0))
            print("  [SKIP] %s（--fast）" % name, flush=True)
            continue
        t0 = time.time()
        res = subprocess.run(cmd, capture_output=True, text=True,
                             encoding="utf-8", errors="replace")
        dt = time.time() - t0
        out = ((res.stdout or "") + (res.stderr or "")).strip()
        ok = res.returncode == 0
        results.append((name, ok, dt))
        print("  [%s] %-30s %6.1fs" % ("OK  " if ok else "FAIL", name, dt), flush=True)
        # 2026-12-16 m46：全绿时也补打 pytest 的摘要行。原先只在失败时打尾部，成功时把
        # "N passed, M skipped in ..." 吞掉（迁移交接 §7-1 的坑：--fast 又跳过全量 → 看不到摘要）。
        if ok and name.startswith("pytest"):
            hits = [ln.strip() for ln in (res.stdout or "").splitlines()
                    if re.search(r"\b\d+ (passed|failed|errors?|skipped)\b", ln)]
            if hits:
                print("         pytest 摘要：" + hits[-1][:240], flush=True)
        # m67：全绿时也把 faulthandler 的 access-violation 噪声计数打出来（原先只有失败时才看得到 stderr）。
        if name.startswith("pytest"):
            print("         pytest AV 噪声（Windows fatal exception: access violation）：%d 行"
                  % count_av_noise(out), flush=True)
        # 只在失败时打印尾部：全绿时 pytest 的 faulthandler 噪声会把结论淹掉
        # （实测：全绿但日志里有 80+ 条 access violation 报告，见自主推进记录 §2.13）。
        if not ok:
            tail = out.splitlines()[-6:] if out else []
            for line in tail:
                print("         " + line, flush=True)

    bad = [r for r in results if r[1] is False]
    print()
    print("四项检查：%s，总耗时 %.1f 秒" %
          ("全部通过" if not bad else "有 %d 项失败" % len(bad), time.time() - t_all))
    if bad:
        for name, _ok, _dt in bad:
            print("  失败: %s" % name)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
