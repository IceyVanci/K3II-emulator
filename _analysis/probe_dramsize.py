
import sys, json
sys.path.insert(0, ".")
from k3ii.board import load
from k3ii.engine.cpu import Cpu
img = open("_analysis/p0_image.bin","rb").read()

def trial(size, n=780000):
    b = load("k3ii")
    b["ram"][0]["size"] = size
    cpu = Cpu(img, mode="strict", with_devices=True, board=b)
    st = cpu.run(max_ins=n)
    return st

for size in (0x80000000, 0x7FF00000, 0x40000000, 0x7FFF0000):
    st = trial(size)
    print("dram size 0x%08X -> ins=%d stop=%s journal=%d console=%d exc=%s"
          % (size, st["instructions"], st["stop_reason"], st["journal"],
             st["console_chars"], st["exceptions"]["counts"]))
