p = "docs/PENTAX-K3II-进度与技术细节-2026-11-29.md"
s = open(p, encoding="utf-8").read()
add = open("_analysis/_c57.md", encoding="utf-8").read()
if "## 14. GFX" in s:
    i = s.find("## 14. GFX")
    s = s[:i]
open(p,"w",encoding="utf-8",newline="\n").write(s.rstrip("\n") + "\n\n" + add)
print("ok, chars=%d" % len(open(p,encoding="utf-8").read()))