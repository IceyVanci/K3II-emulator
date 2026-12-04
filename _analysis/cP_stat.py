
import json, statistics
d=json.load(open("_analysis/_irqstim.json"))
n=len(d)
disp=sum(1 for r in d if r["disp"]>0)
ent=sum(1 for r in d if r["entry"])
zero=[r["irq"] for r in d if r["n"]==0]
vals=sorted(r["n"] for r in d)
big=[ (r["irq"], r["n"]) for r in d if r["n"]>500 ]
print("tested            :", n)
print("display-region hit:", disp)
print("display entry hit :", ent)
print("instruction count : min %d  median %d  max %d" % (vals[0], statistics.median(vals), vals[-1]))
print("zero-execution    :", zero)
print("high (>500)       :", big)
print("all go to tramp   :", all(r["first"][0]=="02151C34" for r in d if r["n"]>0))
