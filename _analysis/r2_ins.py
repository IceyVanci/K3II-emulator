p = "docs/PENTAX-K3II-进度与技术细节-2026-11-29.md"
s = open(p, encoding="utf-8").read()
add = open("_analysis/_c12.md", encoding="utf-8").read()
anchor = "\n---\n\n## 12. 风险与明确不做的事"
i = s.find(anchor)
assert i > 0
open(p,"w",encoding="utf-8",newline="\n").write(s[:i] + "\n" + add.rstrip("\n") + "\n" + s[i:])
print("inserted, chars=%d" % len(open(p,encoding="utf-8").read()))