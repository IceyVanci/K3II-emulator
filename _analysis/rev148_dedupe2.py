
# -*- coding: utf-8 -*-
"""更稳的去重：第二块与第一块的最长公共前缀 = 被重复的内容。"""
import io, re
P = "docs/PENTAX-K3II-进度与技术细节-2026-11-29.md"
s = io.open(P, encoding="utf-8").read()
marker = "## 73. 按键链的完整调用路径与「全链 0 次」的结论（2026-12-01 06:26）"
idx = [m.start() for m in re.finditer(re.escape(marker), s)]
b0, b1 = idx[0], idx[1]
# 最长公共前缀
n = 0
while b0 + n < b1 and s[b0 + n] == s[b1 + n]:
    n += 1
# 回退到换行边界
cut = s.rfind("\n", b1, b1 + n)
if cut < 0:
    cut = b1 + n
print("公共前缀 %d 字符，删除区间 [%d, %d)" % (n, b1, cut))
print("删除内容开头:", s[b1:min(b1+50,len(s))].replace("\n", " "))
print("删除区间之后紧接:", s[cut:cut+50].replace("\n", " "))
s2 = s[:b1] + s[cut:]
io.open(P, "w", encoding="utf-8", newline="\n").write(s2)
print("文档 %d -> %d 字符" % (len(s), len(s2)))
# 复验
s3 = io.open(P, encoding="utf-8").read()
print("§73 标记剩余次数:", len(re.findall(re.escape(marker), s3)))
