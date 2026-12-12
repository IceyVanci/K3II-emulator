
import json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = r"F:\gfx100s-emulator\pentax\_analysis"
d = json.load(open(os.path.join(HERE, "m23_core1_dyn.json"), encoding="utf-8"))
log = d["log"]
print("log entries:", len(log))
def cnt(lo, hi, name):
    sel = [e for e in log if lo <= (e[2] or 0) < hi]
    print("%-46s %d 条" % (name, len(sel)))
    for e in sel[:12]:
        print("    pc=0x%08X -> 0x%08X 值=0x%08X" % (e[0], e[1], e[2]))
cnt(0x02000000, 0x0300F000, "值落在镜像/代码段 [0x02000000,0x0300F000)")
cnt(0x00100000, 0x00200000, "值落在 [0x00100000,0x00200000) TCM 区")
cnt(0x01000000, 0x01100000, "值落在 [0x01000000,0x01100000)")
cnt(0xC0000000, 0xC0010000, "值落在 SRAM [0xC0000000,0xC0010000)")
n = d["n_list"]
print("n_count:", len(n))
print("n:", n)
from collections import Counter
w = Counter()
for row in d["bit_api_writes"]:
    addr = row[0]
    w[(addr - 0xF8101000 - 0x100)//4] += 1
print("word histogram:", dict(sorted(w.items())))
# 每个字的位图
bits = {}
for row in d["bit_api_writes"]:
    addr, val = row[0], row[1]
    widx = (addr - 0xF8101000 - 0x100)//4
    bits.setdefault(widx, []).append(val.bit_length()-1)
for k in sorted(bits):
    print("  word#%d bits=%s" % (k, sorted(bits[k])))
print("sram hits:", json.dumps(d["sram_writes_1FF0"], ensure_ascii=False))

