p = "docs/PENTAX-K3II-进度与技术细节-2026-11-29.md"
s = open(p, encoding="utf-8").read().rstrip("\n")
add = open("_analysis/_tail.txt", encoding="utf-8").read()
open(p,"w",encoding="utf-8").write(s + "\n\n" + add)
print("done")