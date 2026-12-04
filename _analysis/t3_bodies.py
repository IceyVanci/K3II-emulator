# -*- coding: utf-8 -*-
"""T-3：从 TCB 保存的栈里找出每个任务的「任务体入口」。
   背景：+0x0C 那个 arg 指针的 +8 处是小整数（0x08/0x0B/0x12…），
   所以「[[arg]+8] = 任务体」这个早先的推断**站不住**；真正可靠的来源是保存的栈帧。
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
img = open(os.path.join(here, "p0_image.bin"), "rb").read()
cpu, _ = S.restore(img, S.read(os.path.join(root, "_checkpoints", "boot.k3s")),
                   mode="strict", with_devices=True)
mu = cpu.mu
TB, ST = 0x409F8008, 0xF0
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), "little")
    except Exception: return None
def u8(a):
    try: return bytes(mu.mem_read(a, 1))[0]
    except Exception: return -1
IMG_LO, IMG_HI = 0x02000000, 0x03010000
rows = []
for slot in range(96):
    t = TB + slot * ST
    state = u8(t + 0x3B)
    if state <= 0: continue
    sp = u32(t + 0xE0)
    body = None; found_at = None
    if sp and 0x40000000 <= sp < 0x40C00000:
        for k in range(0, 0x60, 4):
            v = u32(sp + k)
            if v is not None and IMG_LO <= v < IMG_HI:
                body = v; found_at = k; break
    rows.append((slot, state, u8(t + 0x3A), sp, body, found_at))
print("槽 状态 优先级 保存SP      任务体入口   （栈内偏移）")
same = {}
for slot, state, prio, sp, body, at in rows:
    if body is None:
        print(" %2d  %3d  %3d  0x%08X  <栈里没找到镜像地址>" % (slot, state, prio, sp or 0))
    else:
        print(" %2d  %3d  %3d  0x%08X  0x%08X   (+0x%02X)" % (slot, state, prio, sp, body, at))
        same.setdefault(body, []).append(slot)
print()
print("== 同一任务体的槽（前 15 组）==")
for body, slots in sorted(same.items(), key=lambda kv: -len(kv[1]))[:15]:
    print("   0x%08X  %d 个槽: %s" % (body, len(slots), slots[:12]))
