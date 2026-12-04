# -*- coding: utf-8 -*-
p="_analysis/P12-poll-chain.md"
s=open(p,encoding="utf-8").read()
n=s.count("\\`")
s=s.replace("\\`","`")
open(p,"w",encoding="utf-8",newline="\n").write(s)
print("replaced",n,"occurrences")
print("remaining backslash-tick:", s.count("\\`"))
