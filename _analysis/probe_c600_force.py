
import sys, json, copy
sys.path.insert(0, ".")
from k3ii.board import load
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

base = load("k3ii")
b0 = copy.deepcopy(base)
for d in b0["devices"]:
    if d["name"] in ("blk_c600", "blk_c700"):
        d["force"] = {}
cpu = Cpu(img, mode="strict", with_devices=True, board=b0)
st = cpu.run(max_ins=4000000)
print("no-force: ins=%d stop=%s pc=%s writes=%d console=%d" % (
    st["instructions"], st["stop_reason"], st["pc"], st["device_writes"], st["console_chars"]))
for r in cpu.journal.records[-2:]:
    print("   #%d %s 0x%08X size=%d pc=0x%08X" % (r.seq, r.kind, r.addr, r.size, r.pc))
print()
cpu2 = Cpu(img, mode="strict", with_devices=True, board=base)
st2 = cpu2.run(max_ins=4000000)
print("with-force: ins=%d stop=%s writes=%d console=%d" % (
    st2["instructions"], st2["stop_reason"], st2["device_writes"], st2["console_chars"]))
