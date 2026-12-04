
"""dkH: 实测 ISwitch 三个读取器（0x0209C0FC/0x0209C140/0x0209C184）对 id 的解释。

把假对象的 +0x28 指向镜像里的开关号表 0x020BE3F0（构造器里就是这么装的），
再给三组不同位图，看「哪些 id 被判为按下 / 松开 / 变化」。
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import unicorn.arm_const as A
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from k3ii.engine import snapshot as S
from k3ii.host.keypad import KeyPad, OBJ

IMG = os.path.join(here, "p0_image.bin")
CK = os.path.join(os.path.dirname(here), "_checkpoints", "boot.k3s")
c, _ = S.restore(open(IMG, "rb").read(), S.read(CK), mode="strict", with_devices=True)
pad = KeyPad(c); uc = pad.uc
uc.mem_write(OBJ + 0x28, (0x020BE3F0).to_bytes(4, "little"))     # 构造器装的就是这张表

MASKS = {0: 0x15, 1: 0x22, 2: 0x90}
for g, m in MASKS.items():
    pad.set_buttons(m); pad.sample(g)
print("当前矩阵字节 g0=0x15 g1=0x22 g2=0x90（= id 0x00/0x02/0x04, 0x07/0x0B, 0x0C/0x0D... 见下）")

def call(fn, sid):
    pad._call(fn, [OBJ, sid])
    return uc.reg_read(A.UC_ARM_REG_R0)

for fn, nm in ((0x0209C0FC, "pressed"), (0x0209C140, "released"), (0x0209C184, "changed")):
    hits = [sid for sid in range(0x34) if call(fn, sid) != 0]
    print("%-9s -> id 命中: %s" % (nm, " ".join("0x%02X" % h for h in hits)))
print()
print("=== 逐 id 打印 (group,mask) 与三读取器结果 ===")
import struct
def rd32(a): return struct.unpack_from("<I", open(IMG,"rb").read(), a-0x02000000)[0]
img = open(IMG, "rb").read()
def r32(a): return struct.unpack_from("<I", img, a-0x02000000)[0]
for sid in range(0x32):
    g = r32(0x020BE3F0 + 8*sid); m = r32(0x020BE3F0 + 8*sid + 4)
    print("id 0x%02X group=%d mask=0x%02X  pressed=%d released=%d changed=%d"
          % (sid, g, m, call(0x0209C0FC, sid), call(0x0209C140, sid), call(0x0209C184, sid)))
