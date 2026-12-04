import io
p = "docs/PENTAX-K3II-进度与技术细节-2026-11-29.md"
s = open(p, encoding="utf-8").read()
cut = s.find("### 11.11")
assert cut > 0, "找不到 11.11"
head = s[:cut].rstrip("\n")
parts = [open("_analysis/_c%d.md" % i, encoding="utf-8").read().rstrip("\n") for i in (1,2,3)]
out = head + "\n\n" + "\n\n".join(parts) + "\n"
open(p, "w", encoding="utf-8", newline="\n").write(out)
print("rebuilt, chars=%d lines=%d" % (len(out), out.count(chr(10))+1))