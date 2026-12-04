
import sys, collections
sys.path.insert(0, ".")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)

# 预扫：所有 BL / B 站点 -> 目标
blmap = {}
bmap = {}
for off in range(0, N - 4, 4):
    w = int.from_bytes(img[off:off+4], "little")
    top = w & 0xFF000000
    if top not in (0xEB000000, 0xEA000000):
        continue
    d = w & 0xFFFFFF
    if d & 0x800000:
        d -= 0x1000000
    a = BASE + off
    t = (a + 8 + d*4) & 0xFFFFFFFF
    (blmap if top == 0xEB000000 else bmap)[a] = t
print("BL sites", len(blmap), "B sites", len(bmap))

cpu = Cpu(img, mode="strict", with_devices=True)
calls = []          # (ins, site, target) for ins > WINDOW
WINDOW = 3_000_000
sp_at_wfi = []

def on_code(uc, address, size, user):
    if cpu.ins >= WINDOW:
        t = blmap.get(address)
        if t is not None:
            calls.append((cpu.ins, address, t))
    if address in cpu.wait_sites:
        sp_at_wfi.append((cpu.ins, address, uc.reg_read(UC_ARM_REG_SP),
                          uc.reg_read(UC_ARM_REG_CPSR)))
cpu.mu.hook_add(unicorn.UC_HOOK_CODE, on_code)

st = cpu.run(max_ins=4000000)
print("stop", st["stop_reason"], "ins", st["instructions"], "calls in window", len(calls))
print("wfi hits:", len(sp_at_wfi))
for h in sp_at_wfi[-3:]:
    print("   ins=%d at 0x%08X sp=0x%08X cpsr=0x%08X" % h)

# 最后 60000 条指令里进入过的「函数入口」（按 BL 目标统计，按出现顺序）
tail = [c for c in calls if c[0] >= 3_480_000]
order = []
seen = set()
cnt = collections.Counter()
for ins, site, tgt in tail:
    cnt[tgt] += 1
    if tgt not in seen:
        seen.add(tgt)
        order.append((ins, tgt))
print()
print("functions entered in last 60k instructions (first appearance order):")
for ins, tgt in order[:40]:
    print("   ins=%-9d 0x%08X  x%d" % (ins, tgt, cnt[tgt]))
print("total distinct targets in tail:", len(order))
