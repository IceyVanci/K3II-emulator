
import sys, struct, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from capstone import *
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
def u32(a):
    o=a-BASE
    return struct.unpack_from("<I",IMG,o)[0] if 0<=o<=N-4 else None
def txt(a,n=48):
    o=a-BASE
    return "".join(chr(c) if 32<=c<127 else "." for c in IMG[o:o+n]) if 0<=o<N else ""
def dis(lo,hi,label):
    print("=== %s 0x%08X..0x%08X ==="%(label,lo,hi))
    for i in md.disasm(bytes(IMG[lo-BASE:hi-BASE]),lo):
        extra=""
        if "[pc," in i.op_str:
            try:
                imm=int(i.op_str.split("#")[1].rstrip("]"),0); t=i.address+8+imm; v=u32(t)
                extra="  ; [0x%08X]=0x%08X"%(t,v or 0)
            except Exception: pass
        print("  0x%08X  %-8s %-26s%s"%(i.address,i.mnemonic,i.op_str,extra))
    print("")
dis(0x02524C08,0x02524C60,"调用者 vfn 0x02524C08（vtable@0x02A5BDD0）")
print("=== 该类的虚表 0x02A5BDB0..0x02A5BE10 ===")
for a in range(0x02A5BDB0,0x02A5BE18,4):
    v=u32(a); tag=""
    if v and 0x02000000<=v<0x03000000:
        s=txt(v,20); tag=" -> 0x%08X"%v
        if sum(1 for c in s[:14] if 32<=ord(c)<127)>=8: tag+="  '%s'"%s
    print("   0x%08X = 0x%08X%s"%(a,v or 0,tag))
print("")
print("=== 配置记录 0x029DE648 (+0x28) ===")
for a in range(0x029DE648,0x029DE678,4):
    print("   0x%08X = 0x%08X"%(a,u32(a) or 0))
print("")
import unicorn
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu
c=Cpu(IMG, mode="strict", with_devices=True); uc=c.mu
PORT=0x40B2BAF0
ev=[]; wr=[]; rd=[]
def code(uc,address,size,user):
    ev.append((c.ins,address,uc.reg_read(UC_ARM_REG_LR),uc.reg_read(UC_ARM_REG_R0),uc.reg_read(UC_ARM_REG_R1),uc.reg_read(UC_ARM_REG_R2)))
def mread(uc,access,address,size,value,user):
    if address==0x30080014:
        rd.append((c.ins,address,int.from_bytes(bytes(uc.mem_read(address,size)),"little"),uc.reg_read(UC_ARM_REG_LR)))
    if address==0x30080013:
        uc.mem_write(0x30080014, b"\xA5\x00")
def mwrite(uc,access,address,size,value,user):
    if PORT+0x38 <= address < PORT+0x68:
        wr.append((c.ins,address,size,value,uc.reg_read(UC_ARM_REG_PC)))
uc.hook_add(unicorn.UC_HOOK_CODE, code, begin=0x02524C08, end=0x02524D08)
uc.hook_add(unicorn.UC_HOOK_CODE, code, begin=0x02518B10, end=0x02518BE8)
uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, mwrite)
uc.hook_add(unicorn.UC_HOOK_MEM_READ, mread)
c.timer_enable=True
st=c.run(max_ins=16_100_000)
print("stop=%s ins=%d  轨迹条数=%d"%(st["stop_reason"],st["instructions"],len(ev)))
for e in ev[:30]: print("   ins=%-10d pc=0x%08X lr=0x%08X r0=0x%08X r1=0x%08X r2=0x%08X"%e)
print("0x30080014 读（注入 0xA5）:")
for it in rd[:8]: print("   ins=%-10d value=0x%04X lr=0x%08X"%it)
print("端口对象 +0x38..+0x68 写:")
for it in wr[:16]: print("   ins=%-10d addr=0x%08X size=%d value=0x%08X pc=0x%08X"%it)
print("端口 +0x30..+0x6F: %s"%bytes(uc.mem_read(PORT+0x30,0x40)).hex())
g=int.from_bytes(bytes(uc.mem_read(0x40409A10,4)),"little")
print("全局镜像 [0x40409A10]=0x%08X -> %s"%(g, bytes(uc.mem_read(g,0x20)).hex() if 0x40000000<=g<0x60000000 else "非RAM"))
