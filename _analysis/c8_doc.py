
import io
p = "docs/PENTAX-K3II-总体现状-2026-11-29.md"
ADD = open("_analysis/_sec910.txt","r",encoding="utf-8").read()
s = open(p,"r",encoding="utf-8").read()
open(p,"w",encoding="utf-8").write(s.rstrip()+"\n"+ADD)
print("appended, new len", len(s)+len(ADD))
