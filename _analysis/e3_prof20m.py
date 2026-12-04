
import sys
sys.path.insert(0,".")
from k3ii.engine.cpu import Cpu
from k3ii.board import load
img=open("_analysis/p0_image.bin","rb").read()

def run(overrides, max_ins):
    board=load("k3ii")
    for e in board["devices"]:
        if e["name"] in overrides: e["profile"]=overrides[e["name"]]
    c=Cpu(img, mode="strict", with_devices=True, board=board)
    c.timer_enable=True
    st=c.run(max_ins=max_ins)
    return st

N=20_000_000
for label, ov in [("默认（ready-forced）", {}),
                  ("ddrreg=ready-not-forced", {"ddrreg":"ready-not-forced"})]:
    st=run(ov,N)
    txt=st["console"].replace("\r","\\r").replace("\n","\\n")[:40]
    print("%-26s ins=%-10d stop=%-18s chars=%-3d console=%s" % (
        label, st["instructions"], st["stop_reason"], st["console_chars"], txt), flush=True)
