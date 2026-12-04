# -*- coding: utf-8 -*-
"""E-2：逐个把阻塞任务放进「就绪链」，让调度器自然派发它，看它碰什么硬件。

为什么不再调用固件的 make_ready：实测它对 state==2 的任务会走 0x021365E0
→ 尾跳 0x02127FD4（立即切上下文），根本不会返回，没法安全地包一层调用。
所以这里直接做 make_ready 在「不在等待链上」时会做的事：
    ready_head = 0x40308E1C + 优先级*8
    node       = tcb + 0x68（就和固件一样）
    双向链表尾插，然后 tcb+0x3B = 4（就绪）
"""
import sys, os, collections, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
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

results = []
t_all = time.time()
for slot in range(NSLOT):
    cpu, _ = S.restore(data, snap, mode="strict", with_devices=True)
    mu = cpu.mu
    t = TB + slot*ST
    if r8(mu, t+0x3B) != 2:
        continue
    prio = r8(mu, t+0x3A)
    head = READY + prio*8
    node = t + 0x68
    # 先把它从等待链上摘下来（节点在 tcb+0）
    fl, bl = r32(mu, t), r32(mu, t+4)
    if fl != t:
        w32(mu, bl, fl); w32(mu, fl+4, bl)
    w32(mu, t, t); w32(mu, t+4, t)
    # 插入就绪链
    hfl, hbl = r32(mu, head), r32(mu, head+4)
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
    cpu._stop_reason = ""
    try:
        cpu.run(entry=mu.reg_read(15), max_ins=cpu.ins + RUN_INS)
    except Exception:
        cpu._stop_reason = "异常"
    mu.hook_del(hw)
    st = r8(mu, t+0x3B)
    uart = ""
    for d in cpu.router.devices:
        if hasattr(d, "get_text"): uart = d.get_text(); break
    results.append((slot, prio, st, cpu._stop_reason, writes, addrs, uart, cpu.timer_ticks))
    print("槽%2d 优先级=0x%02X 终态=0x%02X stop=%-22s %s 顶=%s ticks=%d 控制台=%r (%.0fs)"
          % (slot, prio, st, cpu._stop_reason, dict(writes.most_common(5)),
             ["0x%08X:%d" % x for x in addrs.most_common(3)], cpu.timer_ticks, uart[:24],
             time.time()-t_all), flush=True)

print()
print("== 碰过 DPU / 显示 / 帧缓冲 的任务 ==")
any_hit = False
for slot, prio, st, reason, w, addrs, uart, ticks in results:
    if w.get("DPU") or w.get("DISP") or w.get("FB"):
        any_hit = True
        print("  槽%2d DPU=%d DISP=%d FB=%d 顶=%s" % (slot, w.get("DPU",0), w.get("DISP",0),
              w.get("FB",0), ["0x%08X:%d" % x for x in addrs.most_common(5)]))
if not any_hit: print("  （没有任何任务写到 DPU/显示/帧缓冲）")
print("总用时 %.0fs" % (time.time()-t_all))
