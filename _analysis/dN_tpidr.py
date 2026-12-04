
import sys
sys.path.insert(0,".")
import unicorn.arm_const as AC
names=[n for n in dir(AC) if n.startswith("UC_ARM_REG_")]
print("total", len(names))
for n in names:
    nl=n.upper()
    if "TPIDR" in nl or "C13" in nl or "CP_REG" in nl or "ITSTATE" in nl:
        print("  %-28s = %s" % (n, getattr(AC,n)))
print()
print("ids 105..125:")
inv={}
for n in names:
    inv.setdefault(getattr(AC,n),[]).append(n)
for i in range(105,126):
    print("  %d: %s" % (i, inv.get(i,["(未命名)"])))
