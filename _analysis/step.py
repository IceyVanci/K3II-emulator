"""快速推进：跑一遍，只打印一行结论 + 最后几条未知访问。

用法: py -3 _analysis/step.py [max_ins] [mode]
"""
import json
import sys

sys.path.insert(0, ".")
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin", "rb").read()
max_ins = int(sys.argv[1]) if len(sys.argv) > 1 else 200000
mode = sys.argv[2] if len(sys.argv) > 2 else "strict"
cpu = Cpu(img, mode=mode, with_devices=True)
st = cpu.run(entry=0x02000200, max_ins=max_ins)
exc = st["exceptions"]
print("ins=%-8d pc=%s stop=%s err=%s" % (st["instructions"], st["pc"], st["stop_reason"], st["error"]))
print("exc=%s svc=%s" % (exc["counts"], exc["svc_numbers"]))
recs = cpu.journal.records
print("journal=%d" % len(recs))
for r in recs[-12:]:
    print("  #%d ins=%d %s %-10s addr=0x%08X size=%d val=0x%08X pc=0x%08X %s"
          % (r.seq, r.ins, r.kind, r.region, r.addr, r.size, r.value, r.pc, r.reason))
print("tailpcs:", [("0x%08X" % p, c) for p, c in __import__("collections").Counter(cpu.tail_pc).most_common(6)])
print("tailreads:", cpu.router.tail_reads(4))
print("console(%d): %r" % (st["console_chars"], st["console"][:600]))
for d in cpu.router.devices:
    if hasattr(d, "get_hex"):
        print("usio tx=%d dropped=%d raw=%s" % (d.tx_count, d.dropped, d.get_hex()[:200]))
print("hot:", st["hot_reads"][:6])
print("device_writes=%d logged=%d" % (st["device_writes"], len(cpu.router.log)))
if __import__("os").environ.get("WRITELOG"):
    n = int(__import__("os").environ.get("WRITELOG"))
    print("device write log (last %d):" % n)
    for pc, addr, val, size in cpu.router.log[-n:]:
        print("   pc=%08X addr=%08X val=%08X size=%d" % (pc, addr, val, size))
groups = {}
for r in recs:
    groups.setdefault((r.kind, r.addr >> 12), 0)
    groups[(r.kind, r.addr >> 12)] += 1
print("pages:", {"%s@%03X" % (k[0], k[1]): v for k, v in sorted(groups.items(), key=lambda x: -x[1])[:12]})
