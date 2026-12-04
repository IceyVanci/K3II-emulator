
"""dkF: 动态实测（不改 k3ii/、不改镜像）—— 24 个矩阵位逐一置位，看固件自己的采样结果。

只用已存在于项目里的 k3ii.host.keypad.KeyPad + 恢复 boot 快照；
调用的是固件自己的 CMatrixSwitchService::sample(0x0209BFE8) 与 copy(0x0209C0A0)。
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))

from k3ii.engine import snapshot as S
from k3ii.host.keypad import KeyPad

IMG = os.path.join(here, "p0_image.bin")
CK = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
IMG_BYTES = open(IMG, "rb").read()
c, _ = S.restore(IMG_BYTES, S.read(CK), mode="strict", with_devices=True)
pad = KeyPad(c)
uc = pad.uc

print("=== A. 24 位逐一置位：group/bit -> 固件采样到的 current/press ===")
rows = []
for g in range(3):
    for b in range(8):
        pad.set_buttons(0)
        pad.sample(g)                     # 先清一次，让旧值归零
        pad.set_buttons(1 << b)
        v = pad.sample(g)
        rows.append((g, b, v["current"], v["press"], v["release"], v["change"]))
        print("group %d bit %d -> current=0x%02X press=0x%02X release=0x%02X change=0x%02X returned=%s"
              % (g, b, v["current"], v["press"], v["release"], v["change"], v["returned"]))

print()
print("=== B. 三组独立性：同时给三组不同位图 ===")
for g, m in ((0, 0b00010101), (1, 0b00100010), (2, 0b10010000)):
    pad.set_buttons(0); pad.sample(g)
for g, m in ((0, 0b00010101), (1, 0b00100010), (2, 0b10010000)):
    pad.set_buttons(m)
    v = pad.sample(g)
    print("group %d mask 0x%02X -> current=0x%02X press=0x%02X" % (g, m, v["current"], v["press"]))
print()
print("矩阵对象 +0x09/+0x0A/+0x0B =", [uc.mem_read(pad.OBJ + 9 + i, 1)[0] for i in range(3)])

print()
print("=== C. 0x0209C0A0 把 3 个矩阵字节原样拷到状态缓冲 byte0..2 ===")
DEST = pad.OBJ + 0x80
uc.mem_write(DEST, b"\x00" * 16)
ok = pad._call(0x0209C0A0, [pad.OBJ, DEST])
print("call ok:", ok, " dest[0..4] =", list(uc.mem_read(DEST, 5)))