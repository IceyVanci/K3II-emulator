import sys, os, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
for v in (0x02752FA4, 0x02752074, 0x02795764, 0x0279532C):
    pat = struct.pack('<I', v); i = -1; hits = []
    while True:
        i = img.find(pat, i+1)
        if i < 0: break
        hits.append(BASE + i)
    print('  %08X : 镜像里 %d 处 %s' % (v, len(hits), ' '.join('%08X'%h for h in hits[:12])))
print()
print('=== 0x02A58F54 / 0x02A5xxxx 附近的 vtable（显示层对象用的）===')
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
for a in (0x02A58F54, 0x02A75E74, 0x02A73EBC, 0x02A6A000):
    vals = [int.from_bytes(img[a-BASE+4*i:a-BASE+4*i+4],'little') for i in range(8)]
    print('  %08X: %s' % (a, ' '.join('%08X'%v for v in vals)))
