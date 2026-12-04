
# -*- coding: utf-8 -*-
import sys, os, json, pathlib, hashlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
os.chdir(ROOT)
print("== 关键文件 ==")
for rel in ("_analysis/p0_image.bin", "_checkpoints/boot.k3s"):
    p = ROOT / rel
    if p.exists():
        print("  %-28s %10d 字节 sha256=%s" % (rel, p.stat().st_size,
              hashlib.sha256(p.read_bytes()).hexdigest()))
    else:
        print("  %-28s 不存在" % rel)
for p in sorted((ROOT/"_checkpoints").iterdir()):
    print("  checkpoint: %-24s %10d 字节" % (p.name, p.stat().st_size))
print()
print("== 设备清单（名称 base size driver status）==")
bj = json.loads((ROOT/"k3ii"/"board"/"k3ii.json").read_text(encoding="utf-8"))
print("  名字=%s image_base=0x%08X reset_entry=0x%08X" % (bj["name"], bj["image_base"], bj["reset_entry"]))
for d in bj["devices"]:
    print("    %-14s base=0x%08X size=0x%-6X driver=%-10s %s"
          % (d.get("name","?"), d.get("base",0), d.get("size",0), d.get("driver","?"), d.get("status","?")))
print()
print("== docs 全部 ==")
for p in sorted((ROOT/"docs").glob("*.md")):
    print("    %-64s %7d 字节" % (p.name, p.stat().st_size))
print()
print("== _analysis 计数 ==")
print("  .py=%d .md=%d .txt=%d .png=%d 总文件=%d" % (
  len(list((ROOT/"_analysis").glob("*.py"))), len(list((ROOT/"_analysis").glob("*.md"))),
  len(list((ROOT/"_analysis").glob("*.txt"))), len(list((ROOT/"_analysis").glob("*.png"))),
  sum(1 for _ in (ROOT/"_analysis").rglob("*") if _.is_file())))
