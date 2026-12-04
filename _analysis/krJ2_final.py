
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0]
def dis(lo,hi,label):
    print("=== %s 0x%08X..0x%08X ==="%(label,lo,hi))
    for i in md.disasm(bytes(IMG[lo-BASE:hi-BASE]),lo):
        print("  0x%08X  %-8s %s"%(i.address,i.mnemonic,i.op_str))
    print("")
dis(0x2703c30,0x2703c70,"0x2703c40")
dis(0x2703b70,0x2703bb0,"0x2703b78")
dis(0x2703ba0,0x2703bd0,"0x2703ba4")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
c=Cpu(IMG, mode="strict", with_devices=True); uc=c.mu
PORT=0x40B2BAF0
wr=[]; rd=[]; svc=[]
def mread(uc,access,address,size,value,user):
    if address==0x30080014:
        rd.append((c.ins,int.from_bytes(bytes(uc.mem_read(address,size)),"little"),uc.reg_read(UC_ARM_REG_LR)))
    if address==0x30080013:
        uc.mem_write(0x30080014, b"\xA5\x00")
def mwrite(uc,access,address,size,value,user):
    if PORT <= address < PORT+0x68:
        wr.append((c.ins,address,size,value,uc.reg_read(UC_ARM_REG_PC)))
def code(uc,address,size,user):
    ins=bytes(uc.mem_read(address,4))
    if (int.from_bytes(ins,"little") & 0x0F000000)==0x0F000000:
        svc.append((c.ins,address,int.from_bytes(ins,"little"),uc.reg_read(UC_ARM_REG_LR)))
uc.hook_add(unicorn.UC_HOOK_MEM_READ, mread)
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, mwrite)
uc.hook_add(unicorn.UC_HOOK_CODE, code, begin=0x02800000, end=0x03000000)
uc.hook_add(unicorn.UC_HOOK_CODE, code, begin=0x02000000, end=0x02800000)
c.timer_enable=True
st=c.run(max_ins=15_850_000)
print("stop=%s ins=%d"%(st["stop_reason"],st["instructions"]))
print("0x30080014 的读（注入 0xA5 后）：")
for ins,v,lr in rd[:10]: print("   ins=%d value=0x%04X lr=0x%08X"%(ins,v,lr))
print("端口对象 0x40B2BAF0 的写 %d 条（前 20）:"%len(wr))
for it in wr[:20]: print("   ins=%d addr=0x%08X size=%d value=0x%08X pc=0x%08X"%it)
print("端口 +0x30..+0x6F: %s"%bytes(uc.mem_read(PORT+0x30,0x40)).hex())
print("端口 +0x00..+0x2F: %s"%bytes(uc.mem_read(PORT,0x30)).hex())
g=int.from_bytes(bytes(uc.mem_read(0x40409A10,4)),"little")
print("全局 [0x40409A10]=0x%08X"%g)
if 0x40000000<=g<0x60000000: print("  镜像: %s"%bytes(uc.mem_read(g,0x20)).hex())
print("全镜像 svc 执行 %d 条（前 10）:"%len(svc))
for ins,pc,w,lr in svc[:10]: print("   ins=%d pc=0x%08X word=0x%08X lr=0x%08X"%(ins,pc,w,lr))
