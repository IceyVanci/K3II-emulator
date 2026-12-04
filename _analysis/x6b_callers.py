# -*- coding: utf-8 -*-
"""X-6b：同上，但把调用站点映射回「所在函数」，并一直往上走到任务体入口。"""
import sys, os, collections, bisect
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
N = len(data)

def sxt(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v

callers = collections.defaultdict(set)
for off in range(0, N - 4, 4):
    w = int.from_bytes(data[off:off + 4], "little")
    if (w & 0x0F000000) != 0x0B000000:
        continue
    site = BASE + off
    imm = sxt(w & 0xFFFFFF, 24) << 2
    tgt = (site + 8 + imm) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N:
        callers[tgt].add(site)

BODIES = {0x0282097C: "槽2", 0x026FEA50: "工人", 0x027DAD70: "槽4", 0x027491F8: "槽6/8",
          0x027BB35C: "槽7/9", 0x027E019C: "槽15", 0x027E0E1C: "槽16", 0x0251C55C: "槽17",
          0x0251C968: "槽18", 0x0259F818: "槽19", 0x024D5B9C: "槽20", 0x02538F30: "槽21",
          0x02539350: "槽22", 0x02513744: "槽23", 0x024ECC20: "槽24", 0x02645BB4: "槽26",
          0x0286CB54: "槽28", 0x027A48B8: "槽63", 0x0279FB80: "槽64", 0x02799D84: "槽65",
          0x02714E1C: "槽66", 0x0275313C: "槽67", 0x026743B0: "槽68", 0x0262C4F4: "槽69",
          0x0258FE18: "槽70", 0x0263A510: "槽71", 0x0250EDB0: "槽72", 0x02558024: "槽73",
          0x02712304: "槽74", 0x025262BC: "槽75", 0x0256B28C: "槽76", 0x02560864: "槽77",
          0x025243C0: "槽79", 0x0252FB98: "槽80", 0x0253584C: "槽81", 0x02782068: "槽83",
          0x0281E484: "槽85", 0x0282743C: "槽87", 0x027DFB24: "槽88", 0x027A9508: "槽82",
          0x02822770: "槽2内", 0x0270C1DC: "调度包装"}

funcs = sorted(set(callers) | set(BODIES))
def enclosing(site):
    i = bisect.bisect_right(funcs, site) - 1
    if i < 0: return None
    f = funcs[i]
    for c in sorted(callers.get(f, []))[:1]:
        pass
    return f

DPU = [0x024F366C, 0x024F41A8, 0x024F4F78, 0x02369C1C, 0x02594F84, 0x02810ECC,
       0x02871684, 0x020BBBD4, 0x022E00AC]

for root in DPU:
    print()
    print("=== 根 0x%08X ===" % root)
    direct = sorted({enclosing(s) for s in callers.get(root, [])})
    print("   直接调用者(所在函数): %s" % ["0x%08X%s" % (d, "["+BODIES[d]+"]" if d in BODIES else "") for d in direct])
    seen = {root}
    cur = direct
    for depth in range(2, 9):
        if not cur: break
        nxt, seg = [], []
        for f in cur:
            if f in seen: continue
            seen.add(f)
            for s in sorted(callers.get(f, [])):
                e = enclosing(s)
                if e and e not in seen:
                    nxt.append(e); seg.append((f, e))
        if not seg: break
        uniq = sorted({b for a, b in seg})
        print("   第%d层: %s" % (depth, ["0x%08X%s" % (u, "["+BODIES[u]+"]" if u in BODIES else "") for u in uniq[:24]]))
        if len(uniq) > 24: print("        ...共 %d" % len(uniq))
        cur = uniq
        if len(seen) > 4000:
            print("        （放弃：范围过大）"); break
