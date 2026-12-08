
# -*- coding: utf-8 -*-
"""m14_r09a —— (1) 0x02152038 附近：内核怎么调切换；(2) SVC 站点分布：折叠前后谁停了。"""
import os, sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
from capstone import *
import profiles
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.host.keypad import KeyPad

IMG=open(os.path.join(HERE,"p0_image.bin"),"rb").read(); BASE=0x02000000; N=len(IMG)
md=Cs(CS_ARCH_ARM,CS_MODE_ARM)

print("=== (1) 返回地址 0x0215203C 前后的内核代码 ===")
for i in md.disasm(bytes(IMG[0x02151FF0-BASE:0x02152060-BASE]), 0x02151FF0):
    mark = "   <<< 返回地址（切换函数从这里被调）" if i.address==0x0215203C else ""
    print("  0x%08X  %-8s %s%s" % (i.address,i.mnemonic,i.op_str,mark))

print()
print("=== (2) SVC 站点 ===")
svcs=[]
for a in range(0x02000000, 0x02000000+N-4, 4):
    w=struct.unpack_from("<I", IMG, a-BASE)[0]
    if (w & 0x0F000000)==0x0F000000:      # ARM SVC 编码 1110 1111 imm24
        svcs.append(a)
print("镜像里的 svc 指令站点：%d 个" % len(svcs))
imm=collections.Counter((struct.unpack_from("<I", IMG, a-BASE)[0] & 0xFFFFFF) for a in svcs)
print("svc 立即数分布（前 10）：", imm.most_common(10))

def measure(cpu, n):
    hits=collections.Counter()
    def hook(uc, address, size, user):
        hits[address]+=1
    hs=[cpu.mu.hook_add(UC_HOOK_CODE, hook, None, a, a) for a in svcs]
    target=cpu.ins+n; entry=cpu.mu.reg_read(UC_ARM_REG_PC); cpu._stop_reason=""
    try: cpu.run(entry=entry, max_ins=target)
    except Exception as e: print("  异常 %r"%(e,))
    for h in hs: cpu.mu.hook_del(h)
    return hits

res={}
for label, collapse in (("折叠前", False), ("折叠后", True)):
    cpu,_=profiles.build("P-resume")
    if collapse:
        kp=KeyPad(cpu); kp.press("KEY91"); kp.collapse(2)
    res[label]=measure(cpu, 1_500_000)
    print("%s：svc 总命中 %d" % (label, sum(res[label].values())))
print()
print("%-12s %-8s %-8s %s" % ("svc 站点", "折叠前", "折叠后", "立即数"))
for a in svcs:
    before, after = res["折叠前"][a], res["折叠后"][a]
    if before or after:
        print("0x%08X   %-8d %-8d %d" % (a, before, after,
              struct.unpack_from("<I", IMG, a-BASE)[0] & 0xFFFFFF))
