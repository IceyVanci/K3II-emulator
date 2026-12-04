
# -*- coding: utf-8 -*-
"""去掉主文档里重复的 §73 块（早期 doc_append 重复追加造成）。"""
import io, re, hashlib
P = "docs/PENTAX-K3II-进度与技术细节-2026-11-29.md"
s = io.open(P, encoding="utf-8").read()
# 找出所有 "## 73. " 起始的段，若某段与前面某段完全相同则删除
marker = "## 73. 按键链的完整调用路径与「全链 0 次」的结论（2026-12-01 06:26）"
idx = [m.start() for m in re.finditer(re.escape(marker), s)]
print("§73 标记出现 %d 次" % len(idx))
if len(idx) >= 2:
    # 第二块从 idx[1] 开始，到下一个 "## 74" 或 "## 73." 之外的内容为止：
    # 更稳的做法：取出第二块，与第一块比较；相同则删除第二块
    def block(i):
        start = idx[i]
        # 结束点：下一个不以 73.x 开头的 ## 标题
        m = re.search(r"\n## (?!73\.)", s[start+10:])
        return (start, start+10+m.start()) if m else (start, len(s))
    a0, a1 = block(0)
    b0, b1 = block(1)
    ba, bb = s[a0:a1], s[b0:b1]
    print("第一块 %d 字符，第二块 %d 字符，相同=%s" % (len(ba), len(bb), ba == bb))
    if ba == bb:
        s2 = s[:b0] + s[b1:]
        io.open(P, "w", encoding="utf-8", newline="\n").write(s2)
        print("已删除重复块，文档 %d -> %d 字符" % (len(s), len(s2)))
    else:
        # 不同则只报告
        print("两块不同，不自动删除。第一块开头:", ba[:60].replace("\n"," "))
        print("第二块开头:", bb[:60].replace("\n"," "))
else:
    print("无需处理")
