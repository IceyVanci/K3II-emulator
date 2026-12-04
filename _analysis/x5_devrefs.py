# -*- coding: utf-8 -*-
"""X-5：静态找出「谁引用了 DPU / 显示 / 帧缓冲 的寄存器地址」。

方法：
  1) 把板级设备表读出来，建立 地址 -> 设备名 的区间表
  2) 在镜像里找所有落在这些区间里的 32 位小端字（= 字面量池里的设备地址）
  3) 对每个命中，从该地址往前 4 字节步进最多 1KB，找最近的 ARM 函数序言
     (stmdb sp!, {..., lr}  即 E92D4xxx / E92Dxxxx 且 bit14(lr)=1)
  4) 按函数聚合输出
"""
import sys, os, json, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
sys.path.insert(0, root)
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
BASE = 0x02000000
board = json.load(open(os.path.join(root, "k3ii", "board", "k3ii.json"), encoding="utf-8"))

regions = []
for d in board["devices"]:
    b = int(str(d["base"]), 0); s = int(str(d["size"]), 0)
    regions.append((b, b + s, d.get("name") or ("blk%08X" % b), d.get("status")))
regions.sort()

def dev_of(v):
    for lo, hi, name, st in regions:
        if lo <= v < hi:
            return name, st
    return None, None

def prev_func(addr):
    """往前找最近的 ARM 函数序言；找不到返回 None。"""
    a = addr - 4
    stop = max(BASE, addr - 0x800)
    while a >= stop:
        off = a - BASE
        if 0 <= off <= len(data) - 4:
            w = int.from_bytes(data[off:off + 4], "little")
            # stmdb sp!, {.., lr}：cond=1110, 100 P U S W L, Rn=1101, reglist 含 bit14
            if (w & 0xFF000000) == 0xE9000000 and ((w >> 21) & 1) == 0 and ((w >> 20) & 1) == 0:
                rn = (w >> 16) & 0xF
                if rn == 13 and (w & 0x4000):
                    return a, w
            if (w & 0xFFFF0000) == 0xE92D0000 and (w & 0x4000):
                return a, w
        a -= 4
    return None

hits = collections.defaultdict(list)   # funcaddr -> [(pooladdr, value, dev)]
words = []
for off in range(0, len(data) - 4, 4):
    v = int.from_bytes(data[off:off + 4], "little")
    if v < 0x10000000 or v >= 0xF0000000:
        continue
    name, st = dev_of(v)
    if name:
        words.append((BASE + off, v, name))

print("设备地址字面量共 %d 处" % len(words))
pending = collections.Counter()
for a, v, name in words:
    pf = prev_func(a)
    if pf is None:
        pending[name] += 1
        continue
    hits[pf[0]].append((a, v, name))
print("能归到函数的 %d 处；找不到序言的 %d 处 (%s)"
      % (sum(len(v) for v in hits.values()),
         sum(pending.values()), dict(pending.most_common(8))))

# 分组打印：显示相关优先
DISP = ("dpu", "blk20a8", "blk200x", "blk200x-hi", "blk2000", "blk2003", "blk20d5")
print()
print("== 显示通路相关（dpu / 0x20A00000 / 0x200xxxxx）==")
rows = []
for f, lst in hits.items():
    dv = [x for x in lst if x[2] in DISP]
    if dv:
        rows.append((f, dv, len(lst)))
for f, dv, tot in sorted(rows):
    names = collections.Counter(x[2] for x in dv)
    print("  函数 0x%08X  显示引用 %d 处 %s  (该函数总设备引用 %d 处)"
          % (f, len(dv), dict(names), tot))
    for a, v, name in dv[:6]:
        print("      池 0x%08X -> 0x%08X  %s" % (a, v, name))

print()
print("== 全部函数按设备引用数排序（前 40）==")
allf = sorted(hits.items(), key=lambda kv: -len(kv[1]))
for f, lst in allf[:40]:
    names = collections.Counter(x[2] for x in lst)
    print("  0x%08X  %2d 处 %s" % (f, len(lst), dict(names.most_common(6))))
