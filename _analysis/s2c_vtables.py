# -*- coding: utf-8 -*-
# S2-c：对象 0x40BBDBB0 有两个 vptr（0x02A68A78 / 0x02A68AB4）。
#       把两个 vtable 的全部方法列出来，扫每个方法里有没有 `str rX,[rY,#0x18]` 或 `strb ...,#0x2c`。
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from k3ii.engine import snapshot as S
data = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
BASE = 0x02000000; N = len(data)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
img = open(os.path.join(here, 'p0_image.bin'), 'rb').read()
cpu, _ = S.restore(img, S.read(os.path.join(root, '_checkpoints', 'boot.k3s')), mode='strict', with_devices=True)
mu = cpu.mu
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a, 4)), 'little')
    except Exception: return None
def scan(fn, lo, hi):
    '在 [lo,hi) 里找写 +0x18 / +0x2c 的指令'
    hits = []
    off = lo - BASE
    if off < 0 or off >= N: return hits
    for ins in md.disasm(data[off:off + (hi - lo)], lo):
        m = ins.mnemonic
        if m.startswith('str') and '#0x18' in ins.op_str:
            hits.append((fn, ins.address, m + ' ' + ins.op_str))
        if m.startswith('str') and '#0x2c' in ins.op_str:
            hits.append((fn, ins.address, m + ' ' + ins.op_str))
    return hits
for VT, label in ((0x02A68A78, 'vptr A'), (0x02A68AB4, 'vptr B')):
    print('== vtable 0x%08X（%s）==' % (VT, label))
    ents = []
    for k in range(0, 0x40, 4):
        v = u32(VT + k)
        if v is None or v == 0 or v > 0xFFFFFFF0: break
        ents.append(v)
    print('   %d 个方法: %s' % (len(ents), ['0x%08X' % e for e in ents]))
    allhits = []
    for i, e in enumerate(ents):
        if not (BASE <= e < BASE + N): continue
        allhits += scan('#%d 0x%08X' % (i, e), e, e + 0x400)
    print('   方法内写 +0x18 / +0x2C 的指令共 %d 条' % len(allhits))
    for fn, a, txt in allhits[:16]:
        print('      %s  ->  0x%08X  %s' % (fn, a, txt))
    print('')
