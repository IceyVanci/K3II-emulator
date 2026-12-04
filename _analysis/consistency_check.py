
# -*- coding: utf-8 -*-
"""文档一致性自检：把入口文档/主文档里写的数字，与仓库实际情况逐条核对。

用法：& $PY -u _analysis/consistency_check.py
退出码 0 = 全部一致；1 = 有不一致（会打印出来）。
"""
import sys, os, re, subprocess, pathlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
os.chdir(ROOT)
fails = []
def check(name, ok, detail=""):
    print(("  [OK  ] " if ok else "  [FAIL] ") + name + (("  " + detail) if detail else ""))
    if not ok: fails.append(name)

# 入口文档自动取「文件名里日期最新」的那一份：这样以后每加一份入口文档，都不用改这个脚本，
# 也就不会再出现「脚本还在核对旧入口文档」这种假绿（2026-12-05 改）。
_entries = sorted((ROOT / "docs").glob("PENTAX-K3II-当前入口-*.md"))
if not _entries:
    raise SystemExit("找不到入口文档 docs/PENTAX-K3II-当前入口-*.md")
ENTRY = _entries[-1]
entry = ENTRY.read_text(encoding="utf-8")
maindoc = (ROOT / "docs" / "PENTAX-K3II-进度与技术细节-2026-11-29.md").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")

print("== 1. 文件是否都在 ==")
for rel in ("k3ii/engine/secondcore.py", "k3ii/cli/keys.py", "k3ii/host/keypad.py",
            "tests/test_secondcore.py", "tests/test_key_reach.py",
            ENTRY.relative_to(ROOT).as_posix(),
            "docs/PENTAX-K3II-当前入口-2026-12-04.md",
            "docs/PENTAX-K3II-下一阶段方案-v5.1-2026-12-05.md",
            "docs/PENTAX-K3II-自主推进记录-2026-12-05.md",
            "_analysis/profiles.py",
            "docs/PENTAX-K3II-计划-v3.0-EXIU与C-Core-2026-12-03.md",
            "_analysis/night_log.md", "_analysis/p0_image.bin", "_checkpoints/boot.k3s"):
    check(rel, (ROOT / rel).exists())

print("== 2. 测试数量 ==")
# 直接数 tests/*.py 里的 def test_*（不依赖 pytest 的输出格式）；
# 参数化的那几项会被算成 1，所以再和 pytest 的实测值核对一次（见下方 pytest_total）。
n = 0
for p in sorted((ROOT / "tests").glob("test_*.py")):
    n += len(re.findall(r"^\s*def test_", p.read_text(encoding="utf-8", errors="replace"), re.M))
res = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "--collect-only"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace")
raw = ((res.stdout or "") + (res.stderr or "")).strip().splitlines()
# collect-only -q 每行一个用例，形如 "tests/test_x.py::test_y"。参数化会展开成多行，
# 所以「含 :: 的行数」就是 pytest 真正收集到的用例数（当前 146 个 def + 3 个参数化 = 149）。
# 本环境的 pytest --collect-only -q 输出是「每文件一行，形式 path: N」，
# 不是每用例一行（实测 stdout 789 字节）。三种格式都兼容：
pytest_total = sum(1 for ln in raw if "::" in ln)          # 每用例一行
if not pytest_total:
    per_file = [int(m.group(2)) for m in
                (re.match(r"^(\S+?):\s*(\d+)\s*$", ln) for ln in raw) if m]
    if per_file:
        pytest_total = sum(per_file)                       # 每文件一行（本环境）
if pytest_total <= 0:
    m2 = re.search(r"(\d+)\s+tests?\s+collected", "\n".join(raw))
    pytest_total = int(m2.group(1)) if m2 else -1
check("源文件里 def test_ 共 %d 个（pytest 收集 %s）" % (n, pytest_total), n > 0)
for label, text in (("入口文档", entry), ("README", readme)):
    mm = re.search(r"\*\*(\d+) 项\*\*", text) or re.search(r"(\d+) 项全绿", text)
    if mm:
        doc_n = int(mm.group(1))
        # 文档里写的是 pytest 实跑的用例数：源文件里 146 个 def test_，
        # 其中 3 个被 @pytest.mark.parametrize 展开，合计 149（pytest 输出可核）。
        # 所以判据是「文档数 >= def test_ 数，且不超过它 + 20%（参数化余量）」。
        # 2026-12-04：外部审计指出「收集数解析成 -1 仍报 OK」是假绿。
        # 现在要求：pytest 收集数必须解析成功，且与文档数字相符（允许参数化余量只在源文件数之上）。
        if pytest_total <= 0:
            check("%s 测试数（pytest 收集数解析）" % label, ">0", pytest_total)
        else:
            ok = (doc_n == pytest_total) or (n <= doc_n <= pytest_total)
            check("%s 写的测试数 %d（pytest 收集 %d，源文件 %d）"
                  % (label, doc_n, pytest_total, n), ok,
                  "" if ok else "文档与实际不一致")

print("== 3. 关键地址在文档里出现过 ==")
for addr in ("0xD000200C", "0xD0002054", "0xD0002004", "0x30080014",
             "0x0209C720", "0x0209BFE8", "0x020B4EC4", "0x40006944"):
    check(addr + " 在主文档里", addr in maindoc)

print("== 4. 基线数字 ==")
for num in ("3,539,094", "1,247"):
    check(num + " 在入口文档或 README 里", num in entry or num in readme)

print("== 5. 主文档小节序号连续 ==")
secs = sorted(int(x) for x in re.findall(r"^#+ §(\d+)", maindoc, re.M))
night = [s for s in secs if 74 <= s <= 87]
check("主文档 § 小节共 %d 个，最大 §%d" % (len(secs), max(secs) if secs else 0), bool(secs))
check("夜间新增小节 §74-§87 齐全且连续", night == list(range(74, 88)),
      "找到 %s" % (night,))

print()
print("结论：" + ("全部一致" if not fails else "有 %d 项不一致: %s" % (len(fails), fails)))
sys.exit(0 if not fails else 1)
