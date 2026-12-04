
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.board import load
img=open("_analysis/p0_image.bin","rb").read()

def run(overrides, max_ins=3_500_000):
    board=load("k3ii")
    for e in board["devices"]:
        if e["name"] in overrides:
            e["profile"]=overrides[e["name"]]
    c=Cpu(img, mode="strict", with_devices=True, board=board)
    c.timer_enable=True
    st=c.run(max_ins=max_ins)
    return st

cases=[
    ("默认", {}),
    ("ddrreg=ready-not-forced", {"ddrreg":"ready-not-forced"}),
    ("imgproc0=busy-sticky", {"imgproc0":"busy-sticky"}),
]
print("%-26s %-12s %-14s %-6s %s" % ("profile","ins","stop","chars","console"))
for label,ov in cases:
    st=run(ov)
    txt=st["console"].replace("\r","\\r").replace("\n","\\n")[:24]
    print("%-26s %-12d %-14s %-6d %s" % (label, st["instructions"], st["stop_reason"],
                                          st["console_chars"], txt))
