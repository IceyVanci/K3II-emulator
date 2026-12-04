import re
BT = chr(96)
p = "_analysis/P8-dsp-exception.md"
s = open(p, encoding="utf-8").read()
print("before: BT+@ =", s.count(BT + "@"), " @+BT =", s.count("@" + BT))
s = re.sub(BT + r"@\*\*(0x[0-9A-Fa-f]+)\*\*" + BT, r"**\1**", s)
s = re.sub(BT + r"@(0x[0-9A-Fa-f]+)" + BT, BT + r"\1" + BT, s)
s = re.sub(r"\s" + BT + r"@", " " + BT, s)
open(p, "w", encoding="utf-8").write(s)
print("after: BT+@ =", s.count(BT + "@"), " @+BT =", s.count("@" + BT))
print()
bad = [(i, l) for i, l in enumerate(s.splitlines(), 1) if "@" in l and BT in l and ("@" + BT) in l or (BT + "@") in l]
for i, l in bad[:20]:
    print(i, l[:160])
