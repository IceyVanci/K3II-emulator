
import sys
sys.path.insert(0,".")
from capstone import *
from unicorn.arm_const import *
from k3ii.engine.cpu import Cpu

img=open("_analysis/p0_image.bin","rb").read()
SCRATCH=0x0F000000
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)

def show(words):
    out=[]
    for w in words:
        ins=list(md.disasm(w.to_bytes(4,"little"),0))
        out.append("%08X=%s" % (w, (ins[0].mnemonic+" "+ins[0].op_str) if ins else "??"))
    return " | ".join(out)

# 编码（先用 capstone 反汇编确认，再执行——上一轮就是因为跳过这步写错了 CP15 编码）
CODES = {
 "LDRT":  [0xE6510000, 0xE12FFF1E],           # ldrt r0,[r1] ; bx lr
 "STRT":  [0xE6410000, 0xE12FFF1E],           # strt r0,[r1] ; bx lr
 "LDRD":  [0xE1C120D0, 0xE12FFF1E],           # ldrd r2,r3,[r1] ; bx lr
 "STRD":  [0xE1C120F0, 0xE12FFF1E],           # strd r2,r3,[r1] ; bx lr
 "LDREX": [0xE1912F9F, 0xE12FFF1E],           # ldrex r2,[r1] ; bx lr
 "STREX": [0xE1812F93, 0xE12FFF1E],           # strex r2,r3,[r1] ; bx lr
 "VMOV":  [0xEE000A10, 0xE12FFF1E],           # vmov s0,r0 ; bx lr
}
for k,v in CODES.items():
    print("%-6s %s" % (k, show(v[:1])))
print()

def run_code(words, setup=None, ins_max=4):
    c=Cpu(img,mode="strict",with_devices=True)
    uc=c.mu
    mapped=False
    try:
        uc.mem_map(SCRATCH, 0x1000); mapped=True
    except Exception: pass
    uc.mem_write(SCRATCH, b"".join(w.to_bytes(4,"little") for w in words))
    saved={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_CPSR,UC_ARM_REG_LR,UC_ARM_REG_PC)}
    c._probing=True
    try:
        if setup: setup(uc)
        err=None
        try:
            uc.emu_start(SCRATCH, 0, 0, ins_max)
        except Exception as e:
            err=repr(e)
        res={r:uc.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)}
        return res, err, uc
    finally:
        for r,v in saved.items(): uc.reg_write(r,v)
        c._probing=False
        if mapped:
            try: uc.mem_unmap(SCRATCH,0x1000)
            except Exception: pass

print("== ARMv7 语义自检（0-E）==")
def setup_mem(uc):
    uc.mem_write(0x40000000, bytes.fromhex("11223344"+"55667788"))
    try: uc.mem_map(0x40000000,0x1000)
    except Exception: pass
    uc.mem_write(0x40000000, bytes.fromhex("1122334455667788"))
    uc.reg_write(UC_ARM_REG_R1, 0x40000000)

for name in ("LDRT","STRT","LDRD","STRD","LDREX","STREX"):
    res,err,uc = run_code(CODES[name], setup_mem)
    mem=bytes(uc.mem_read(0x40000000,8)).hex()
    print("%-6s err=%-42s r0=%08X r2=%08X r3=%08X mem=%s" % (
        name, str(err)[:42], res[UC_ARM_REG_R0], res[UC_ARM_REG_R2], res[UC_ARM_REG_R3], mem))
    try: uc.mem_unmap(0x40000000,0x1000)
    except Exception: pass

# 惰性 VFP：FPEXC.EN=0 时执行 VFP 指令，真机会触发 undef
def setup_fp(uc):
    try:
        uc.reg_write(UC_ARM_REG_FPEXC, 0)
    except Exception as e:
        print("  FPEXC 写入失败:", e)
res,err,uc = run_code(CODES["VMOV"], setup_fp)
print("%-6s err=%-42s FPEXC=%08X" % ("VMOV", str(err)[:42], uc.reg_read(UC_ARM_REG_FPEXC)))

# 取指到未映射地址
c=Cpu(img,mode="strict",with_devices=True)
UC=c.mu
UC.reg_write(UC_ARM_REG_PC, 0x0BAD0000)
try:
    UC.emu_start(0x0BAD0000,0,0,4)
    print("PABT   未触发（会继续执行）")
except Exception as e:
    print("PABT   err=%s" % (str(e)[:60],))
