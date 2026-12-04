# -*- coding: utf-8 -*-
"""S-1：稳态里到底谁在动？——从检查点跑 500 万条，统计各任务体与内核 API 的命中。"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP
from k3ii.engine import snapshot as S

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(root, "_checkpoints", "boot.k3s")
data = open(IMG, "rb").read()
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
API = {0x0212A9C8: "事件等待(句柄)", 0x0212A950: "事件等待(指针)", 0x0213F3D8: "无超时等待",
       0x0213F200: "带超时等待", 0x0213F190: "带超时等待2", 0x0213F008: "make_ready0",
       0x0213F068: "make_ready值", 0x0213F138: "派发", 0x0213F270: "唤醒全部",
       0x021366E8: "让出", 0x02136664: "启动任务", 0x021365E0: "唤醒处理",
       0x0213CFE0: "超时到期", 0x021365A0: "超时检查", 0x02151A30: "空闲循环",
       0x02136FF4: "调度主循环", 0x0213703C: "调度步A", 0x0213709C: "调度步B",
       0x021370B0: "调度步C", 0x0212A6E0: "事件投递", 0x02139D88: "取锁"}
WATCH = {}
WATCH.update(BODIES); WATCH.update(API)
cpu, _ = S.restore(data, S.read(SNAP), mode="strict", with_devices=True)
mu = cpu.mu
cpu.timer_enable = True
hits = collections.Counter(); first = {}
sps = collections.Counter()
def hook(u, address, size, user):
    n = WATCH.get(address)
    if not n: return
    hits[n] += 1
    if n not in first: first[n] = (cpu.ins, cpu.timer_ticks)
    sps[n] = u.reg_read(UC_ARM_REG_SP)
h = mu.hook_add(UC_HOOK_CODE, hook, begin=0x02000000, end=0x03000000)
t0 = cpu.ins
cpu._stop_reason = ""
cpu.run(entry=mu.reg_read(UC_ARM_REG_PC), max_ins=t0 + 5_000_000)
mu.hook_del(h)
print("从检查点跑 %d 条（ticks %d -> %d）stop=%s" % (cpu.ins - t0, 11401, cpu.timer_ticks, cpu._stop_reason))
print()
for name in list(BODIES.values()) + list(API.values()):
    f = first.get(name)
    if hits.get(name) or f:
        print("  %-16s %8d 次  首次 ins=%s t=%s" % (name, hits.get(name, 0),
              f[0] if f else "-", f[1] if f else "-"))
