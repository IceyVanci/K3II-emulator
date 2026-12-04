# -*- coding: utf-8 -*-
import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d = json.load(open("_analysis/s2_ldr_index.json"))
print("索引条目:", len(d))
for t in ["409F8008","40A02B28","40A02B00","40308118","409F2808","025CD6DC","026743B0",
          "40A17008","40B2F998","40A02B24","40A02B2C","40A00000","40A02000","40A03000",
          "40A03234","40A03268","41800000"]:
    print("  0x%s -> %s" % (t, d.get(t, "—")[:3] if t in d else "缺失"))

# 索引里 0x40 开头目标数量的总体分布
import collections
c = collections.Counter()
for k in d:
    c[k[:3]] += 1
print("\n目标地址高 12 位分布前 20:")
for k,v in c.most_common(20): print("   0x%s00000: %d" % (k, v))
print("\n0x409 段:", {k:v for k,v in d.items() if k.startswith("409")})
