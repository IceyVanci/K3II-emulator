# -*- coding: utf-8 -*-
"""一条命令复核 2026-12-13/14/15 的关键结论（E36–E54）。

范围：仅 E36–E54 相关子集（第二核/字库/键矩阵/帧缓存子集、E47/E48/E49/E52/E54、selfcheck）。
**不含 v19 m59–m62 / 路线 A / Playback UI**（那些看 tests/test_ui_realscreen.py 与 sandbox_gate）。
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
    # 子进程统一 UTF-8 输出：否则 Windows 管道会用 cp936，中文标记会变成乱码导致假失败
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    p = subprocess.run([PY] + args, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout, env=env)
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
has_fatal = "固件致命路径" in out and "C Core Prefech Abort before PC-00000040!" in out
step("--core2 exit 0", rc == 0)
step("输出含固件致命路径 + 原文案（E48 更正后的 C Core 文案）", has_fatal,
     "pabt@0x3C" if has_fatal else "缺 '固件致命路径' 或 'C Core Prefech Abort before PC-00000040!'")

print("== 4. 第二核致命处理器真的被执行（E48）==")
rc, out = run(["run_demo.py", "--core2-fatal"])
has_exec = ("【E48 实测】" in out
            and "C Core Prefech Abort before PC-00000040!" in out
            and "0x0000376C" in out
            and "CPSR=0x20000197" in out)   # E56：pabt 入口掩码 A|I（F 保留；旧 0x200000D7）
step("--core2-fatal exit 0", rc == 0)
step("输出含 E48 实测块 + 固件真实输出 + 停在 0x376C + E56 掩码 0x20000197", has_exec)

print("== 5. 第二核诊断模式：不该出现 fatal ==")
rc, out = run(["run_demo.py", "--core2-diag"])
step("--core2-diag exit 0", rc == 0)
step("诊断模式无致命路径", "固件致命路径" not in out)

print("== 6. 界面自检（三种屏幕源 + 标注非空 + 字形统计）==")
rc, out = run(["run_ui.py", "--selfcheck"])
step("--selfcheck exit 0", rc == 0)
step("自检含字形缓存统计行", "字形缓存：" in out)
step("自检含字形图集状态行（E51 接线）", "字形图集：" in out)

print("== 7. E49：会话关闭不再与 Uc 释放竞争（子进程 exit 0）==")
child = (
    "import pathlib, sys, threading, time\n"
    "ROOT = pathlib.Path(r'%s')\n"
    "sys.path.insert(0, str(ROOT))\n"
    "from k3ii.ui.session import EmulatorSession, load_cold_machine\n"
    "cpu = load_cold_machine(max_ins=300000)\n"
    "s = EmulatorSession(machine_factory=lambda: cpu)\n"
    "s.start(); s.boot('cold')\n"
    "t = threading.Thread(target=lambda: s.run(10**8)); t.start()\n"
    "time.sleep(0.2)\n"
    "s.close(timeout=1.0)\n"
    "print('E49 child ok flag=%%s' %% s.thread_alive_after_close)\n"
) % ROOT
rc, out = run(["-c", child])
step("E49 兜底形态 exit 0", rc == 0, (out.strip().splitlines()[-1] if out.strip() else "")[:80])

print("== 8. E52：SVC 走固件自己的向量（0x08 -> 0x377C）==")
rc, out = run(["run_demo.py", "--core2-svc-fw"])
step("--core2-svc-fw exit 0", rc == 0)
step("输出含 E52 块 + 固件向量路径",
     "【E52】" in out and "0x08 -> 0x377C" in out and "重定向" in out)

print("== 9. E54：ARMv7 权限语义（AP=2 用户只读 / XN=1 唯一阻塞 / DACR 0x5555FFFF）==")
rc, out = run(["-u", "_analysis/m41_armv7_perms.py"])
step("m41_armv7_perms.py exit 0", rc == 0, (out.strip().splitlines()[-1] if out.strip() else "")[:80])
ok_e54 = (
    "0x00000912" in out and "AP=2(URO_SRW(用户只读))" in out and "XN=1 dom=8" in out
    and "AP1 XN0 dom8 (0x502)" in out and "0x3C=False" in out
    and "AP2 XN0 dom8 (0x902)" in out and "0x3C=True" in out
    and "AP0 XN1 dom0 manager (0x012)" in out and "0x3C=True" in out
    and "DACR 0x5555FFFF" in out
)
step("矩阵：AP=1 User 拒 / AP=2 XN0 放行 / XN1 拒 / dom0 manager 放行 + DACR 0x5555FFFF", ok_e54)

print()
print("范围：E36–E54 子集（不含 m59–m62 / 路线 A）")
print("结论：" + ("全部通过" if not fails else "有 %d 项失败: %s" % (len(fails), fails)))
sys.exit(0 if not fails else 1)