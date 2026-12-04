
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.board import load
img=open("_analysis/p0_image.bin","rb").read()

def run(overrides, max_ins=6_000_000):
    board=load("k3ii")
    for e in board["devices"]:
        if e["name"] in overrides: e["profile"]=overrides[e["name"]]
    c=Cpu(img, mode="strict", with_devices=True, board=board)
    c.timer_enable=True
    st=c.run(max_ins=max_ins)
    return st, c

print("%-24s %-9s %-8s %-8s %-7s %-10s %s" % ("profile","ins","pc","writes","wfi","journal","console"))
for label, ov in [("默认 ready-forced", {}),
                  ("ddrreg=ready-not-forced", {"ddrreg":"ready-not-forced"}),
                  ("imgproc0=busy-sticky", {"imgproc0":"busy-sticky"})]:
    st,c=run(ov)
    print("%-24s %-9d %-8s %-8d %-7d %-10d %r" % (
        label, st["instructions"], st["pc"], st["device_writes"],
        st["wfi"], st["journal"], st["console"][:24]), flush=True)
