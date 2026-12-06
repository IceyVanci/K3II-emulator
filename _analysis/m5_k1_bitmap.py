import sys, os, struct
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
here = os.path.dirname(os.path.abspath(__file__))
img = open(os.path.join(here,'p0_image.bin'),'rb').read()
BASE = 0x02000000
def lit(a):
    o = a - BASE; return int.from_bytes(img[o:o+4],'little')
for a in (0x024F4A98, 0x024F3BB4, 0x024F3BB8, 0x024F3BBC):
    print('  @%08X = %08X' % (a, lit(a)))
bm = lit(0x024F4A98)
print('所有权位图候选地址 = %08X' % bm)
import struct as st
pat = st.pack('<I', bm); i = -1; slots = []
while True:
    i = img.find(pat, i+1)
    if i < 0: break
    slots.append(BASE+i)
print('镜像里等于该地址的字面量槽: %d 处 %s' % (len(slots), ' '.join('%08X'%s for s in slots[:10])))
