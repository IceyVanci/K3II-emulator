# -*- coding: utf-8 -*-
"""s1_nametab: parse the 0x020D1xxx GCC typeinfo name blob and resolve _ZTS/_ZTI/vtable chains."""
import struct, sys, io

IMG = "_analysis/p0_image.bin"
BASE = 0x02000000
data = open(IMG, "rb").read()
N = len(data)
def u32(a): return struct.unpack_from("<I", data, a - BASE)[0]
def u8(a): return data[a - BASE]
def s_at(a, n): return data[a-BASE:a-BASE+n]

def parse_blob(start, end):
    """Walk <dectlen><name> NUL-separated typeinfo name strings."""
    out = []
    a = start
    while a < end:
        print("scan at 0x%08X" % a)
        break
    # heuristic: find runs where a decimal prefix matches following identifier
    import re
    i = start - BASE
    j = end - BASE
    blob = data[i:j]
    # tokenize: sequences of digits followed by [A-Za-z_0-9]*
    pos = 0
    while pos < len(blob):
        m = re.match(rb"([0-9]{1,3})([A-Za-z][A-Za-z0-9_]*)", blob[pos:])
        if m and int(m.group(1)) == len(m.group(2)):
            name = m.group(2).decode()
            out.append((BASE + i + pos, int(m.group(1)), name))
            pos += m.end()
            # skip optional NUL / padding
            while pos < len(blob) and blob[pos] in (0,):
                pos += 1
        else:
            pos += 1
    return out

if __name__ == "__main__":
    ent = parse_blob(0x020D1000, 0x020D2A00)
    print("entries:", len(ent))
    for a, ln, nm in ent:
        print("0x%08X len=%2d %s" % (a, ln, nm))
