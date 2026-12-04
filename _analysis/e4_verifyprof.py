
import sys
sys.path.insert(0,".")
from k3ii.board import load, build_devices
for prof in ("ready-forced","ready-not-forced"):
    b=load("k3ii")
    for e in b["devices"]:
        if e["name"]=="ddrreg": e["profile"]=prof
    devs=build_devices(b)
    d=[x for x in devs if x.name=="ddrreg"][0]
    print("%-18s profile=%-18s force=%s word(0x24)=0x%08X" % (prof, d.profile, d.force, d.word(0x24)))
# 再看 imgproc0
for prof in ("busy-self-clear","busy-sticky"):
    b=load("k3ii")
    for e in b["devices"]:
        if e["name"]=="imgproc0": e["profile"]=prof
    devs=build_devices(b)
    d=[x for x in devs if x.name=="imgproc0"][0]
    print("%-18s profile=%-18s self_clear=%s" % (prof, d.profile, d.self_clear))
