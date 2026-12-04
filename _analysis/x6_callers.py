# -*- coding: utf-8 -*-
"""X-6：谁调用 DPU 驱动？—— 从 DPU 寄存器写点反查调用链，一直走到任务体入口。

反查表：扫描全镜像的 ARM bl / blx 立即数，建 target -> [callers]。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
N = len(data)

def sxt(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v

callers = collections.defaultdict(set)   # target -> {site}
nbl = 0
for off in range(0, N - 4, 4):
    w = int.from_bytes(data[off:off + 4], "little")
    if (w & 0x0F000000) != 0x0B000000:
        continue
    if (w & 0xF0000000) not in (0xE0000000, 0x00000000, 0x10000000, 0x20000000,
                                0x30000000, 0x40000000, 0x50000000, 0x60000000,
                                0x70000000, 0x80000000, 0x90000000, 0xA0000000,
                                0xB0000000, 0xC0000000, 0xD0000000):
        continue
    site = BASE + off
    imm = sxt(w & 0xFFFFFF, 24) << 2
    tgt = (site + 8 + imm) & 0xFFFFFFFF
    if BASE <= tgt < BASE + N:
        callers[tgt].add(site)
        nbl += 1
print("bl/blx 站点 %d 个，覆盖目标 %d 个函数" % (nbl, len(callers)))

DPU = [0x024F366C, 0x024F41A8, 0x024F4F78, 0x02369C1C, 0x02594F84, 0x02810ECC,
       0x02871684, 0x020BBBD4, 0x022E00AC]
BODIES = {0x0282097C: "槽2", 0x026FEA50: "工人", 0x027DAD70: "槽4", 0x027491F8: "槽6/8",
          0x027BB35C: "槽7/9", 0x027E019C: "槽15", 0x027E0E1C: "槽16", 0x0251C55C: "槽17",
          0x0251C968: "槽18", 0x0259F818: "槽19", 0x024D5B9C: "槽20", 0x02538F30: "槽21",
          0x02539350: "槽22", 0x02513744: "槽23", 0x024ECC20: "槽24", 0x02645BB4: "槽26",
          0x0286CB54: "槽28", 0x027A48B8: "槽63", 0x0279FB80: "槽64", 0x02799D84: "槽65",
          0x02714E1C: "槽66", 0x0275313C: "槽67", 0x026743B0: "槽68", 0x0262C4F4: "槽69",
          0x0258FE18: "槽70", 0x0263A510: "槽71", 0x0250EDB0: "槽72", 0x02558024: "槽73",
          0x02712304: "槽74", 0x025262BC: "槽75", 0x0256B28C: "槽76", 0x02560864: "槽77",
          0x025243C0: "槽79", 0x0252FB98: "槽80", 0x0253584C: "槽81", 0x02782068: "槽83",
          0x0281E484: "槽85", 0x0282743C: "槽87", 0x027DFB24: "槽88", 0x027A9508: "槽82"}

def name(a):
    return BODIES.get(a, "0x%08X" % a)

for root in DPU:
    print()
    print("=== DPU 函数 0x%08X 的直接调用者 ===" % root)
    cs = sorted(callers.get(root, []))
    if not cs:
        print("   （没有直接 bl 调用者 —— 可能被函数指针调用）")
    for c in cs[:20]:
        tag = BODIES.get(c)
        print("   站点 0x%08X  (所在函数需再查)%s" % (c, ("  即任务体 " + tag) if tag else ""))
    # BFS 3 层
    seen = {root}
    frontier = [root]
    for depth in range(1, 4):
        nxt = []
        found = []
        for f in frontier:
            for c in callers.get(f, []):
                if c in seen: continue
                seen.add(c); nxt.append(c); found.append((f, c))
        if not found: break
        print("  -- 第 %d 层调用者 --" % depth)
        for f, c in found[:25]:
            tag = BODIES.get(c)
            print("     0x%08X <- 0x%08X%s" % (f, c, ("  【任务体 " + tag + "】") if tag else ""))
        if len(found) > 25:
            print("     ...共 %d 个" % len(found))
        frontier = nxt
