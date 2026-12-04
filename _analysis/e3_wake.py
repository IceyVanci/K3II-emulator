# -*- coding: utf-8 -*-
"""E-3：修好「继续跑」的入口，再逐个把阻塞任务放进就绪链看它碰什么硬件。"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
TB, ST, NSLOT = 0x409F8008, 0xF0, 96
READY = 0x40308E1C
data = open(IMG, "rb").read(); snap = S.read(SNAP)
RUN_INS = 1_200_000

def z(a):
    if 0x20800000 <= a < 0x20830000: return "DPU"
    if 0x20000000 <= a < 0x20040000: return "DISP"
    if 0x20A00000 <= a < 0x20D00000: return "FB"
    if 0x30000000 <= a < 0x40000000: return "IO300"
    if 0xD0000000 <= a < 0xE0000000: return "IO_D000"
    if 0xF8000000 <= a < 0xFC000000: return "IO_F8"
    if 0xFFF00000 <= a < 0xFFFF0000: return "IO_FFF"
    if 0x40000000 <= a < 0x48000000: return "DDR"
    if 0x3F000000 <= a < 0x41000000: return "SRAM"
    if 0x02000000 <= a < 0x03000000: return "IMG"
    return "other"

def r8(mu, a): return int.from_bytes(bytes(mu.mem_read(a, 1)), "little")
def r32(mu, a): return int.from_bytes(bytes(mu.mem_read(a, 4)), "little")
def w8(mu, a, v): mu.mem_write(a, bytes([v & 0xFF]))
def w32(mu, a, v): mu.mem_write(a, int(v & 0xFFFFFFFF).to_bytes(4, "little"))

def advance(cpu, limit):
    """从当前 PC 继续跑，直到指令数到 limit 或真的停住。"""
    guard = 0
    while cpu.ins < limit:
        guard += 1
        if guard > 4000:
            cpu._stop_reason = cpu._stop_reason or "guard"
            return
        cpu._stop_reason = ""
        cpu.run(entry=cpu.mu.reg_read(UC_ARM_REG_PC), max_ins=limit)
        if cpu._stop_reason in ("uc-error", "strict-unknown-access", "strict-noexec",
                                "max-instructions", "guard"):
            return
        if cpu._stop_reason == "idle-wfi":
            return

results = []
t_all = time.time()
for slot in list(range(NSLOT)) + [-1]:
    cpu, _ = S.restore(data, snap, mode="strict", with_devices=True)
    mu = cpu.mu
    tag = "基线(不唤醒)" if slot < 0 else ("槽%2d" % slot)
    if slot >= 0:
        t = TB + slot*ST
        if r8(mu, t+0x3B) != 2: continue
        prio = r8(mu, t+0x3A)
        head = READY + prio*8
        node = t + 0x68
        fl, bl = r32(mu, t), r32(mu, t+4)
        if fl != t:
            w32(mu, bl, fl); w32(mu, fl+4, bl)
        w32(mu, t, t); w32(mu, t+4, t)
        hbl = r32(mu, head+4)
        w32(mu, node, head); w32(mu, node+4, hbl)
        w32(mu, hbl, node); w32(mu, head+4, node)
        w8(mu, t+0x3B, 4)
        p = r32(mu, t+0x50)
        if p and not (0x02000000 <= p < 0x03000000):
            w32(mu, p, 0)
    writes = collections.Counter(); addrs = collections.Counter()
    def on_w(u, access, address, size, value, user, w=writes, ad=addrs):
        w[z(address)] += 1; ad[address] += 1
    hw = mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
    cpu.timer_enable = True
    ins0, tk0 = cpu.ins, cpu.timer_ticks
    advance(cpu, cpu.ins + RUN_INS)
    mu.hook_del(hw)
    st = r8(mu, t+0x3B) if slot >= 0 else -1
    uart = ""
    for d in cpu.router.devices:
        if hasattr(d, "get_text"): uart = d.get_text(); break
    results.append((slot, st, cpu._stop_reason, dict(writes), dict(addrs), uart, cpu.timer_ticks))
    print("%s 终态=0x%02X stop=%-20s 前进=%d ticks=%d->%d %s 顶=%s 控制台=%r (%.0fs)"
          % (tag, st & 0xFF, cpu._stop_reason, cpu.ins-ins0, tk0, cpu.timer_ticks,
             dict(writes.most_common(5)), ["0x%08X:%d" % x for x in addrs.most_common(3)],
             uart[:24], time.time()-t_all), flush=True)

print()
print("== 碰过 DPU / 显示 / 帧缓冲 的任务 ==")
base = [r for r in results if r[0] < 0]
bb = base[0] if base else None
for slot, st, reason, w, addrs, uart, ticks in results:
    if slot < 0: continue
    if w.get("DPU") or w.get("DISP") or w.get("FB"):
        print("  槽%2d DPU=%d DISP=%d FB=%d 顶=%s"
              % (slot, w.get("DPU",0), w.get("DISP",0), w.get("FB",0),
                 ["0x%08X:%d" % x for x in sorted(addrs.items(), key=lambda kv:-kv[1])[:5]]))
print()
if bb: print("基线（不唤醒任何任务）：%s 顶=%s" % (bb[3], ["0x%08X:%d" % x for x in sorted(bb[4].items(), key=lambda kv:-kv[1])[:6]]))
print("总用时 %.0fs" % (time.time()-t_all))
