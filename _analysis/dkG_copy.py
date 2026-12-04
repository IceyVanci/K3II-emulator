
"""dkG: 实测第二步 —— CMatrixSwitchService::copy(0x0209C0A0) 把 3 个矩阵字节拷到状态 byte0..2。"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
from k3ii.host.keypad import KeyPad, OBJ

IMG = os.path.join(here, "p0_image.bin")
CK = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
c, _ = S.restore(open(IMG, "rb").read(), S.read(CK), mode="strict", with_devices=True)
pad = KeyPad(c); uc = pad.uc

# 用固件自己的 sample 把三组填成 0x15 / 0x22 / 0x90
for g, m in ((0, 0x15), (1, 0x22), (2, 0x90)):
    pad.set_buttons(m); pad.sample(g)
print("矩阵对象 +0x09/+0x0A/+0x0B =", ["0x%02X" % uc.mem_read(OBJ + 9 + i, 1)[0] for i in range(3)])

DEST = OBJ + 0x80
uc.mem_write(DEST, b"\x00" * 16)
ok = pad._call(0x0209C0A0, [OBJ, DEST])
print("0x0209C0A0(dst=%08X) ok=%s  dst[0..4]=%s" % (DEST, ok, ["0x%02X" % b for b in uc.mem_read(DEST, 5)]))

# 再验 ISwitch 的按下/抬起读取器（0x0209C0FC/0x0209C140/0x0209C184）对 id 的解释
print()
print("=== ISwitch 读取器实测：当前位图 group0=0x15, group1=0x22, group2=0x90 ===")
for fn, nm in ((0x0209C0FC, "pressed(id)"), (0x0209C140, "released(id)"), (0x0209C184, "changed(id)")):
    out = []
    for sid in (0x00, 0x01, 0x04, 0x05, 0x06, 0x07, 0x08, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x1E):
        pad._call(fn, [OBJ, sid])
        out.append("0x%02X:%d" % (sid, uc.reg_read(0x00000050) if False else 0))
    # 用返回值需要直接读 r0：_call 不改 r0 之后状态，简单再调一次逐个取
    vals = []
    for sid in (0x00, 0x01, 0x04, 0x05, 0x06, 0x07, 0x08, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x1E):
        import unicorn.arm_const as A
        pad._call(fn, [OBJ, sid])
        vals.append("0x%02X=%d" % (sid, uc.reg_read(A.UC_ARM_REG_R0)))
    print("%-12s %s" % (nm, " ".join(vals)))
