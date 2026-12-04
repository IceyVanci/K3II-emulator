
# -*- coding: utf-8 -*-
"""项目清单：给审计报告提供可核对的事实。"""
import sys, os, json, pathlib, re, hashlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
os.chdir(ROOT)

print("== 顶层目录 ==")
for p in sorted(ROOT.iterdir()):
    if p.is_dir():
        n = sum(1 for _ in p.rglob("*") if _.is_file())
        print("  %-16s %5d 个文件" % (p.name + "/", n))
    else:
        print("  %-16s %7d 字节" % (p.name, p.stat().st_size))
print()
print("== k3ii 包结构（行数）==")
for p in sorted((ROOT / "k3ii").rglob("*.py")):
    rel = p.relative_to(ROOT).as_posix()
    print("  %-40s %5d 行" % (rel, sum(1 for _ in p.open(encoding="utf-8", errors="replace"))))
print()
print("== tests（文件 / def test_ 数）==")
tot = 0
for p in sorted((ROOT / "tests").glob("test_*.py")):
    n = len(re.findall(r"^\s*def test_", p.read_text(encoding="utf-8", errors="replace"), re.M))
    tot += n
    print("  %-42s %3d" % (p.name, n))
print("  合计 def test_ = %d" % tot)
print()
print("== 板级 JSON 设备清单 ==")
bj = json.loads((ROOT / "k3ii" / "board" / "k3ii.json").read_text(encoding="utf-8"))
devs = bj.get("devices") or bj.get("peripherals") or []
print("  JSON 顶层键:", list(bj.keys()))
if isinstance(devs, list):
    print("  设备数 = %d" % len(devs))
    from collections import Counter
    c = Counter(d.get("status", "?") for d in devs if isinstance(d, dict))
    print("  状态分布:", dict(c))
    for d in devs[:40]:
        if isinstance(d, dict):
            print("    %-12s base=0x%08X size=0x%-6X driver=%-10s status=%s"
                  % (d.get("name","?")[:12], d.get("base",0), d.get("size",0),
                     d.get("driver","?"), d.get("status","?")))
print()
print("== 关键文件 ==")
for rel in ("_analysis/p0_image.bin", "_checkpoints/boot.k3s", "_research/kii_decoded.bin",
            "_research/k3ii_decoded.bin"):
    p = ROOT / rel
    if p.exists():
        h = hashlib.sha256(p.read_bytes()).hexdigest()[:32]
        print("  %-32s %10d 字节 sha256=%s" % (rel, p.stat().st_size, h))
    else:
        print("  %-32s (不存在)" % rel)
print()
print("== docs 文档数与最新 5 个 ==")
ds = sorted((ROOT / "docs").glob("*.md"), key=lambda p: p.stat().st_mtime)
print("  docs/*.md 共 %d 个" % len(ds))
for p in ds[-5:]:
    print("    %-60s %7d 字节" % (p.name, p.stat().st_size))
print()
print("== _analysis 脚本数 ==")
print("  .py = %d ; .md = %d ; .txt = %d" % (
    len(list((ROOT/"_analysis").glob("*.py"))),
    len(list((ROOT/"_analysis").glob("*.md"))),
    len(list((ROOT/"_analysis").glob("*.txt")))))
