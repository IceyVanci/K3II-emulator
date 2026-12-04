
# -*- coding: utf-8 -*-
"""一键验收：把本项目的全部硬性检查跑一遍并汇总。

为什么需要：项目有 4 套互相独立的验收（单元测试 / 板级基线 / LV 参考驱动 / 确定性），
过去要分别记四条命令，容易漏。这个脚本把它们串起来，最后给一行总结。

用法：
    py _analysis/verify_overnight.py          # 全部跑（约 6 分钟）
    py _analysis/verify_overnight.py --quick  # 跳过 LV（约 2 分钟）
"""
import hashlib
import subprocess
import sys
import time

ROOT = "."

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def run(label, args, timeout=900):
    t0 = time.time()
    p = subprocess.run([sys.executable] + args, cwd=ROOT,
                       capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    dt = time.time() - t0
    tail = [ln for ln in (p.stdout or "").strip().split("\n") if ln.strip()][-1:] 
    ok = (p.returncode == 0)
    print("  [%s] %-28s %5.1fs  %s" % ("OK  " if ok else "FAIL", label, dt,
                                        (tail[0][:60] if tail else "")))
    return ok


def determinism():
    sys.path.insert(0, ROOT)
    from k3ii.engine.cpu import Cpu
    img = open("_analysis/p0_image.bin", "rb").read()

    def one():
        c = Cpu(img, mode="strict", with_devices=True)
        c.timer_enable = True
        st = c.run(max_ins=3_600_000)
        h = hashlib.sha256()
        for r in c.journal.records:
            h.update(("%d|%s|%d|%d|%s|%s\n" % (r.seq, r.kind, r.addr, r.size,
                                               r.value, r.reason)).encode())
        return st["instructions"], h.hexdigest()[:16], len(c.journal.records)

    a, b = one(), one()
    ok = (a == b)
    print("  [%s] %-28s          ins=%d journal=%s x%d"
          % ("OK  " if ok else "FAIL", "两次运行 journal 逐字节相同", a[0], a[1], a[2]))
    return ok


def main() -> int:
    quick = "--quick" in sys.argv
    print("== 一键验收 ==")
    results = []
    results.append(run("单元/集成测试", ["-m", "pytest", "-q"]))
    results.append(run("板级与严格基线", ["_analysis/verify_all.py"]))
    if not quick:
        results.append(run("LV 参考驱动回归", ["_analysis/verify_lv.py"]))
    results.append(determinism())
    print("")
    if all(results):
        print("全部通过（%d/%d）" % (sum(results), len(results)))
        return 0
    print("有失败项（%d/%d）" % (sum(results), len(results)))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
