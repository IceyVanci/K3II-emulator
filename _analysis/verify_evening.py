# -*- coding: utf-8 -*-
"""一条命令复核 2026-12-13 傍晚场的关键结论（E36–E47）。

用法： & "<python>" _analysis/verify_evening.py
返回码：0 = 全部通过；1 = 有失败项。
"""
import os, re, subprocess, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable
fails = []


def step(name, ok, detail=""):
    print(("  [OK  ] " if ok else "  [FAIL] ") + name + (("  " + detail) if detail else ""))
    if not ok:
        fails.append(name)


def run(args, cwd=ROOT, timeout=900):
    p = subprocess.run([PY] + args, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


print("== 1. 关键测试（第二核 / 字形缓存 / 按键矩阵 / 帧缓存）==")
rc, out = run(["-m", "pytest",
               "tests/test_host_core2boot.py", "tests/test_ui_glyph_cache.py",
               "tests/test_ui_frame_cache.py", "tests/test_keypad_matrix.py", "-q"])
tail = out.strip().splitlines()[-1] if out.strip() else ""
step("pytest 子集 exit 0", rc == 0, tail[:100])

print("== 2. 文档一致性 ==")
rc, out = run(["-u", "_analysis/consistency_check.py"])
step("consistency_check exit 0", rc == 0, (out.strip().splitlines()[-1] if out.strip() else "")[:80])

print("== 3. 第二核严格模式：必须如实报固件致命路径（E47）==")
rc, out = run(["run_demo.py", "--core2"])
has_fatal = "固件致命路径" in out and "before PC-0000003C!" in out
step("--core2 exit 0", rc == 0)
step("输出含固件致命路径 + 原文案", has_fatal,
     "pabt@0x3C" if has_fatal else "缺 '固件致命路径' 或 'before PC-0000003C!'")

print("== 4. 第二核诊断模式：不该出现 fatal ==")
rc, out = run(["run_demo.py", "--core2-diag"])
step("--core2-diag exit 0", rc == 0)
step("诊断模式无致命路径", "固件致命路径" not in out)

print("== 5. 界面自检（三种屏幕源 + 标注非空 + 字形统计）==")
rc, out = run(["run_ui.py", "--selfcheck"])
step("--selfcheck exit 0", rc == 0)
step("自检含字形缓存统计行", "字形缓存：" in out)

print()
print("结论：" + ("全部通过" if not fails else "有 %d 项失败: %s" % (len(fails), fails)))
sys.exit(0 if not fails else 1)
