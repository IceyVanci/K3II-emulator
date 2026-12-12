# -*- coding: utf-8 -*-
"""运行时读 0x0100F3A8 的字节，和镜像里的源（0x020E7C08）对比 —— 是不是运行期被改过？"""
import collections, os, struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
from k3ii.engine import secondcore as SC2

IMG = os.path.join(HERE, "p0_image.bin"); BASE = 0x02000000
RESET, HANDOFF, SPIN = 0x02000200, 0xC0001FFC, 0x02000424
TARGET = 0x0100F3A8
img = open(IMG, "rb").read()

host = Cpu(img); host.timer_enable = False
got = {"v": None}
def on_w(u, ac, addr, size, value, user):
    if addr <= HANDOFF < addr + size and value:
        got["v"] = value & 0xFFFFFFFF
host.mu.hook_add(UC_HOOK_MEM_WRITE, on_w)
host.run(entry=RESET, max_ins=700_000)

sc = SC2.SecondCore(host, entry=RESET, sp=0xC0008000, svc_entry="lr_pc")
uc = sc.uc
st = {"n": 0, "spin": 0, "del": False, "hit": False}
def on_code(u, address, size, user):
    st["n"] += 1
    if address == SPIN:
        st["spin"] += 1
        if not st["del"] and st["spin"] >= 2:
            u.mem_write(HANDOFF, got["v"].to_bytes(4, "little")); st["del"] = True
    if address == TARGET and not st["hit"]:
        st["hit"] = True
        try:
            raw = bytes(u.mem_read(TARGET, 16))
        except Exception as exc:
            raw = b""
        print("跑到 0x%08X（ins=%d）时，该处字节：" % (TARGET, st["n"]))
        print("   运行时：%s" % " ".join("%02X" % b for b in raw))
        src = img[0x020E7C08 - BASE: 0x020E7C08 - BASE + 16]
        print("   镜像源(0x020E7C08)：%s" % " ".join("%02X" % b for b in src))
        print("   相同：%s" % (raw == src))
        # 反算运行时这条 b 的目标
        if len(raw) >= 4:
            w = struct.unpack_from("<I", raw, 0)[0]
            imm = w & 0xFFFFFF
            if imm & 0x800000:
                imm -= 0x1000000
            print("   运行时指令 0x%08X -> b 目标 0x%08X" % (w, (TARGET + 8 + imm * 4) & 0xFFFFFFFF))
        u.emu_stop()
uc.hook_add(UC_HOOK_CODE, on_code)
sc.reset(); uc.reg_write(UC_ARM_REG_PC, RESET); sc.pc = RESET
while st["n"] < 1_200_000 and not st["hit"]:
    r = sc.run(max_ins=100_000, timeout_s=60.0)
    if r["reason"] != "count" or r["guard"]:
        print("没到目标；reason=%r pc=0x%08X" % (r["reason"], r["pc"])); break
