# -*- coding: utf-8 -*-
"""s1_types: resolve GCC _ZTS -> _ZTI -> vtable chain for switch/UI classes."""
import struct, re, sys

IMG = "_analysis/p0_image.bin"
BASE = 0x02000000
data = open(IMG, "rb").read()
N = len(data)
U32 = struct.Struct("<I")

def u32(a):
    if a < BASE or a + 4 > BASE + N: return None
    return U32.unpack_from(data, a - BASE)[0]
def wordrefs(val, lo=BASE, hi=BASE+N-4):
    """all addresses a where u32(a)==val (4-aligned)"""
    out = []
    pat = struct.pack("<I", val)
    i = data.find(pat)
    while i >= 0:
        if i % 4 == 0:
            out.append(BASE + i)
        i = data.find(pat, i + 1)
    return out
def parse_blob(start, end):
    out = []
    i = start - BASE; j = end - BASE
    blob = data[i:j]; pos = 0
    while pos < len(blob):
        m = re.match(rb"([0-9]{1,3})([A-Za-z][A-Za-z0-9_]*)", blob[pos:])
        if m and int(m.group(1)) == len(m.group(2)):
            out.append((BASE + i + pos, len(m.group(2)), m.group(2).decode()))
            pos += m.end()
            while pos < len(blob) and blob[pos] == 0: pos += 1
        else:
            pos += 1
    return out

NAMES = parse_blob(0x020D1000, 0x020D2A00)

if __name__ == "__main__":
    want = sys.argv[1:] or ["CSwitchService","CSwitchServiceFactory","CSwitchInformationService",
        "CSwitchInformation","CMatrixSwitchService","ISwitch","INotifySwitch","INotifyCommand",
        "COperationButton","COperationDial","CElectronicDialService","UidDataManager","CUiDataManager",
        "CMainApplication","CDisplayService","IUiEventListener","IMediaEventListener"]
    byname = {nm: a for a, ln, nm in NAMES}
    for w in want:
        a = byname.get(w)
        if a is None:
            print("%-26s NOT IN BLOB" % w); continue
        refs = wordrefs(a)
        print("%-26s name@0x%08X refs=%d -> %s" % (w, a, len(refs), ["0x%08X"%r for r in refs[:8]]))
        for r in refs[:8]:
            # r is likely typeinfo+4 (name pointer slot) or vtable[-1]... 
            ti = r - 4
            print("     slot@0x%08X  prev word=0x%08X  next=0x%08X" % (r, u32(ti) or 0, u32(r+4) or 0))
            ti_refs = wordrefs(ti)
            print("       refs-to-typeinfo(0x%08X): %d -> %s" % (ti, len(ti_refs), ["0x%08X"%x for x in ti_refs[:8]]))
