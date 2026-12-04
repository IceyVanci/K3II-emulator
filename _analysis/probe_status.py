
import sys, json
sys.path.insert(0, ".")
from k3ii.board import load
b = load("k3ii")
print("board devices:", len(b["devices"]))
print("ram:", [(e["name"], e["size"]) for e in b["ram"]])
print("sram:", [(e["name"], e["size"]) for e in b["sram"]])
print("device list:", [e["name"] for e in b["devices"]])
