
"""把帧缓冲 0x20A00000（512x368x4）导成 PNG，看固件到底画了什么。"""
import sys, collections, zlib, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
import unicorn
from unicorn.arm_const import (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_CPSR)
from k3ii.engine import snapshot as S
IMG=open("_analysis/p0_image.bin","rb").read()
c,_=S.restore(IMG, S.read("_checkpoints/boot.k3s"), mode="strict", with_devices=True)
uc=c.mu
TB=0x409F8008+68*0xF0
STUB=0x0F000FF0; STK=0x0F0007F0
try: uc.mem_read(0x0F000000,4)
except Exception: uc.mem_map(0x0F000000,0x1000)
uc.mem_write(STUB, b"\xFE\xFF\xFF\xEA")
pc0=uc.reg_read(UC_ARM_REG_PC); cpsr0=uc.reg_read(UC_ARM_REG_CPSR)
c._pending_irq=None; c._irq_due=False; c._due_irq=None; c._wfi_resume=None
c.timer_enable=False; c.irq_period=0
uc.reg_write(UC_ARM_REG_CPSR,cpsr0|0x80)
uc.reg_write(UC_ARM_REG_LR,STUB); uc.reg_write(UC_ARM_REG_SP,STK)
uc.reg_write(UC_ARM_REG_R0,TB); uc.reg_write(UC_ARM_REG_R1,0)
o={"ok":False}
def p0(uc,address,size,user):
    if address==STUB: o["ok"]=True; unicorn.Uc.emu_stop(uc)
h=uc.hook_add(unicorn.UC_HOOK_CODE,p0)
c.max_ins=c.ins+300_000; c._stop_reason=""
c.run(entry=0x0213F068, max_ins=c.max_ins)
uc.hook_del(h)
uc.reg_write(UC_ARM_REG_SP,0x409F7FF8); uc.reg_write(UC_ARM_REG_CPSR,cpsr0)
SAT=set()
def onread(uc,access,address,size,value,user):
    if 0x20000000<=address<0x30000000 and address not in SAT:
        SAT.add(address)
        try: uc.mem_write(address,(b"\xff"*max(size,4)))
        except Exception: pass
def p(uc,address,size,user):
    if address==0x0213F3D8 and uc.reg_read(UC_ARM_REG_R0)==TB:
        uc.reg_write(UC_ARM_REG_R0,0); uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
uc.hook_add(unicorn.UC_HOOK_MEM_READ,onread)
hc=uc.hook_add(unicorn.UC_HOOK_CODE,p)
c.timer_enable=True; c._stop_reason=""
st=c.run(entry=pc0, max_ins=c.ins+40_000_000)
W,H=512,368
raw=bytes(uc.mem_read(0x20A00000,W*H*4))
# 统计内容
vals=collections.Counter()
for i in range(0,len(raw),4):
    vals[int.from_bytes(raw[i:i+4],"little")]+=1
print("帧缓冲去重颜色数:",len(vals))
for v,n in vals.most_common(8):
    print("   0x%08X  %d 像素"%(v,n))
def png(path,w,h,rows_rgb):
    def chunk(t,d):
        c_=struct.pack(">I",len(d))+t+d
        return c_+struct.pack(">I",zlib.crc32(t+d)&0xFFFFFFFF)
    ihdr=struct.pack(">IIBBBBB",w,h,8,2,0,0,0)
    rawdat=b"".join(b"\x00"+r for r in rows_rgb)
    data=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",ihdr)+chunk(b"IDAT",zlib.compress(rawdat,9))+chunk(b"IEND",b"")
    open(path,"wb").write(data)
rows=[]
for y in range(H):
    line=bytearray()
    base=y*W*4
    for x in range(W):
        b0,b1,b2,b3=raw[base+x*4:base+x*4+4]
        line += bytes((b0,b1,b2))
    rows.append(bytes(line))
png("_analysis/lv_fb.png",W,H,rows)
print("已写 _analysis/lv_fb.png")
