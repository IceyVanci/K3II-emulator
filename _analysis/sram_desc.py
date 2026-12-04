# -*- coding: utf-8 -*-
"""sram_desc.py - 在固件里搜 "地址+掩码" 描述符结构 (8 字节 / 0x24 字节等布局)。

用法: & $PY -u _analysis/sram_desc.py 2>&1 | Out-File -FilePath _analysis/sram_desc.txt -Encoding utf8
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read(); IEND=BASE+len(data)
def u32(a):
    o=a-BASE
    if o<0 or o+4>len(data): return None
    return int.from_bytes(data[o:o+4],"little")
def u16(a):
    o=a-BASE
    return int.from_bytes(data[o:o+2],"little")

def is_addr(v):
    if v is None: return False
    if 0x40000000<=v<=0x401FFFFF: return True
    if 0x30000000<=v<=0x300FFFFF: return True
    if 0xD0000000<=v<=0xD01FFFFF: return True
    if 0xF0000000<=v<=0xFFFFFFFF: return True
    if 0x00100000<=v<=0x0011FFFF: return True
    if 0x01000000<=v<=0x0101FFFF: return True
    if 0x02000000<=v<=0x0300F000: return True
    if 0x00000000<=v<=0x0000FFFF and v>=0x1000: return True
    return False

def is_mask(v):
    return v is not None and v!=0 and v<=0xFFFFFFFF and bin(v).count("1")<=16

# 加载表数据段 (从 sram_loadmap 获得)
SEGS = [("RAMdata1", 0x020D91DC, 0x894, 0x00102800),
        ("RAMdata2", 0x020D9A70, 0xF4,  0x00103094),
        ("MMIO+RAM3", 0x020D9B64, 0x978, 0x00103188),
        ("REG40004000", 0x020D9B64, 0x7B8, 0x40004000),
        ("REG40006000", 0x020DA31C, 0x944, 0x40006000)]
print("=== 加载表数据段 ===")
for n,s,sz,d in SEGS:
    print("  %-12s image 0x%08X..0x%08X (%d B) -> 0x%08X" % (n,s,s+sz,sz,d))

def seg_of(addr):
    # addr(0x0010xxxx) -> image
    if 0x00102800<=addr<0x00103094: return 0x020D91DC + (addr-0x00102800)
    if 0x00103094<=addr<0x00103188: return 0x020D9A70 + (addr-0x00103094)
    if 0x00103188<=addr<0x00103B00: return 0x020D9B64 + (addr-0x00103188)
    return None

print("\n=== 扫描 8 字节 {addr,mask} 连续对 (>=4 对) ===")
found=0
a = BASE
while a < IEND-8*4:
    v0=u32(a); v1=u32(a+4)
    if is_addr(v0) and is_mask(v1):
        n=0; x=a
        while x < IEND-4:
            A=u32(x); B2=u32(x+4)
            if is_addr(A) and is_mask(B2): n+=1; x+=8
            else: break
        if n>=4:
            found+=1
            print("  TABLE @0x%08X  %d entries:" % (a,n))
            for i in range(n):
                A=u32(a+8*i); B2=u32(a+8*i+4)
                print("     [%2d] 0x%08X  mask=0x%08X" % (i,A,B2))
            a = x; continue
    a += 4
print("  8-byte tables found:", found)

print("\n=== 扫描 0x24 字节 / 0x10 字节 记录 (addr@+0) ===")
for stride, fields in ((0x24,[("addr",0),("m5",0x14),("id",0x1C)]),
                       (0x24,[("addr",0),("m4",0x10),("id",0x20)]),
                       (0x10,[("addr",0),("mask",4),("id",8)]),
                       (0x1C,[("addr",0),("mask",0x14),("id",0x18)])):
    hits=0
    a=BASE
    while a < IEND-4*stride:
        ok=True; n=0
        while n<3:
            rec=a+n*stride
            A=u32(rec)
            if not is_addr(A): ok=False; break
            for nm,off in fields[1:]:
                v=u32(rec+off)
                if nm.startswith("m"):
                    if not is_mask(v): ok=False; break
                else:
                    if v is None or v>0xFFFF: ok=False; break
            if not ok: break
            n+=1
        if ok:
            hits+=1
            print("  stride=0x%X @0x%08X %s" % (stride, a, fields))
            for i in range(6):
                rec=a+i*stride
                print("     [%d] %s" % (i, " ".join("%s=0x%08X"%(nm,u32(rec+off) or 0) for nm,off in fields)))
            a += stride*3; continue
        a += 4
    print("  stride=0x%X hits=%d" % (stride,hits))

print("\n=== 所有 0x0010xxxx RAM 指针在 blob 池中出现的位置 (已解析到镜像) ===")
BLOB=0x020DAC60; BEND=BLOB+0xD898
for a in range(BLOB,BEND,4):
    v=u32(a)
    if v is None: continue
    if 0x00100000<=v<=0x0010FFFF:
        img=seg_of(v)
        print("  pool 0x%08X = 0x%08X -> image 0x%08X  %s" % (a, v, img or 0, data[img-BASE:img-BASE+16].hex() if img else ""))
