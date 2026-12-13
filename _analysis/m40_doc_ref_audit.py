
import pathlib, re
ROOT = pathlib.Path(r"F:\gfx100s-emulator\pentax")
docs = [ROOT/"docs"/n for n in (
    "PENTAX-K3II-收口-v16.0-2026-12-13.md",
    "PENTAX-K3II-当前入口-2026-12-13.md",
    "PENTAX-K3II-自主推进-2026-12-13.md",
    "PENTAX-K3II-本轮计划-2026-12-14.md",
    "PENTAX-K3II-缺失项总表-2026-12-05.md",
)]
pat = re.compile(r"_analysis[/\\]([A-Za-z0-9_./\\-]+?\.py)")
missing, seen = set(), set()
for d in docs:
    text = d.read_text(encoding="utf-8", errors="replace")
    for m in pat.finditer(text):
        rel = m.group(1).replace("\\", "/")
        seen.add(rel)
        if not (ROOT/"_analysis"/rel).exists():
            missing.add((d.name, rel))
print("docs 引用的 _analysis 脚本数：", len(seen))
print("缺失：", sorted(missing) if missing else "无")
