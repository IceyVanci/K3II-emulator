import struct, sys
img=open("_analysis/p0_image.bin","rb").read(); BASE=0x02000000; END=BASE+len(img)
def rd(a):
    if not (BASE<=a<END-3): return None
    return struct.unpack_from("<I", img, a-BASE)[0]
def cstr(a, n=64):
    if not (BASE<=a<END): return None
    e=img.find(b"\x00", a-BASE, a-BASE+n)
    if e<0: e=a-BASE+n
    return img[a-BASE:e].decode("latin1")
def classof(vt):
    ti=rd(vt-4); off=rd(vt-8)
    nm=None
    if ti and BASE<=ti<END:
        p=rd(ti+4)
        if p: nm=cstr(p)
    return ti, off, nm
for vt in (0x0274F6C4,0x02754B6C,0x027597BC,0x02760740,0x02731454):
    ti,off,nm=classof(vt)
    print("vtable 0x%08X -> typeinfo=%s offtop=%s name=%r" % (vt, hex(ti) if ti else None, off, nm))
print()
print("pool word 0x0273143C = 0x%08X" % rd(0x0273143C))
print("pool 0x02731440 = 0x%08X, 0x02731444=0x%08X, 0x02731448=0x%08X, 0x0273144C=0x%08X, 0x02731450=0x%08X, 0x02731454=0x%08X" % tuple(rd(a) for a in (0x02731440,0x02731444,0x02731448,0x0273144C,0x02731450,0x02731454)))
