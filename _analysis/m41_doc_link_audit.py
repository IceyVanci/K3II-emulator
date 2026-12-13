
import pathlib, re
ROOT = pathlib.Path(r"F:\gfx100s-emulator\pentax")
docs = [ROOT/"README.md"] + sorted((ROOT/"docs").glob("*.md"))
link = re.compile(r"\]\(([^)\s]+)\)")
missing = []
checked = 0
for d in docs:
    text = d.read_text(encoding="utf-8", errors="replace")
    for m in link.finditer(text):
        t = m.group(1)
        if t.startswith(("http://", "https://", "#", "mailto:")):
            continue
        t = t.split("#")[0]
        if not t:
            continue
        p = (d.parent / t).resolve()
        checked += 1
        if not p.exists():
            missing.append((d.name, t))
print("检查链接数：", checked)
print("缺失数：", len(missing))
for x in sorted(set(missing))[:20]:
    print("  ", x)
