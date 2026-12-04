import struct
IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read(); N=len(data)
def u32(a):
    return struct.unpack_from("<I", data, a-BASE)[0] if BASE<=a<BASE+N-3 else None
def nm(p):
    if not (BASE<=p<BASE+N): return None
    s=data[p-BASE:p-BASE+64]; e=s.find(b"\x00")
    if e>0: s=s[:e]
    try: return s.decode("ascii")
    except Exception: return None
for a in (0x02A754B0, 0x02A754AC, 0x02A754A8, 0x02A754B4):
    print("u32(0x%08X)=0x%08X"%(a,u32(a) or 0))
print("typeinfo-ish check: 0x02A754A8=0x%08X 0x02A754AC=0x%08X"%(u32(0x02A754A8), u32(0x02A754AC)))
for p in (0x02A754A8, 0x02A754AC):
    v=u32(p)
    if v and 0x02000000<=v<0x03000000:
        print("   -> word at that addr: 0x%08X  name=%r"%(u32(v) or 0, nm(u32(v+4) or 0)))
print("refs to 0x02A754B4:", [hex(i+BASE) for i in range(0,N-3,4) if data[i:i+4]==struct.pack("<I",0x02A754B4)])