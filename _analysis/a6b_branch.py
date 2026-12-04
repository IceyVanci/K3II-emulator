
# -*- coding: utf-8 -*-
"""A-6b：按下 S2 之后，快门任务会不会走「发事件」分支？

0x02560838  ldr r0,[r4,#0x3C]      ; 资源对象 0x40B202A8 (0xD0002054 mask 0x02)
0x0256083C  bl  0x02703BD0         ; 低有效读：引脚为 0 -> 返回 1（按下）
0x02560840  cmp r0,#0 / beq        ; 没按就跳过
0x02560848  ldrb r0,[r4,#0xE1]     ; 边沿状态
0x0256084C  cmp r0,#1              ; 上一次是不是没按
0x02560850  moveq r1,#8            ; 事件位 8
0x02560854  addeq r0,r4,#0x88      ; 事件对象
0x02560858  bleq 0x0270C3CC        ; 发事件
所以「0x02560858 被执行的次数」就是「S2 按下被上层接收的次数」。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine import snapshot as S
from k3ii.host.keypad import KeyPad

IMG = os.path.join(here, "p0_image.bin"); SNAP = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
WATCH = {0x025607CC: "读S2(第一处)", 0x025607D4: "第一处按下分支",
         0x0256083C: "读S2(第二处)", 0x02560858: ">>> 发事件(按下)",
         0x02703BD0: "低有效读位助手", 0x0270C3CC: "发事件函数"}
THIS = 0x40C08078

def trial(s2_low, budget=600_000):
    cpu, _ = S.restore(open(IMG,"rb").read(), S.read(SNAP), mode="strict", with_devices=True)
    uc = cpu.mu
    pad = KeyPad(cpu)
    r8 = lambda a: int.from_bytes(bytes(uc.mem_read(a,1)),"little")
    pad.set_level(0xD0002054, 0x02, 0 if s2_low else 1)
    hits = collections.Counter()
    def hook(u, address, size, user):
        if address in WATCH: hits[WATCH[address]] += 1
    h = uc.hook_add(UC_HOOK_CODE, hook)
    cpu._stop_reason = ""
    r = cpu.run(entry=uc.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + budget)
    uc.hook_del(h)
    return hits, r8(THIS+0xD1), r8(THIS+0xE1)

for label, low in (("S2 高（未按）", False), ("S2 拉低（按下）", True)):
    hits, d1, e1 = trial(low)
    print("%-16s D1=%d E1=%d" % (label, d1, e1))
    for k in ("读S2(第一处)", "第一处按下分支", "读S2(第二处)", ">>> 发事件(按下)", "低有效读位助手", "发事件函数"):
        print("    %-18s %d" % (k, hits.get(k, 0)))
    print()
