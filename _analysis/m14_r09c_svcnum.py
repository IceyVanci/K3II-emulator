
# -*- coding: utf-8 -*-
"""m14_r09c —— 在 SVC 向量处读「刚才那条 svc 的立即数」：折叠前后各跑 2,000,000 条，
看哪个服务号消失（那个号就是通向调度切换的入口）。"""
import os, sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR
from k3ii.host.keypad import KeyPad

IMG=open(os.path.join(HERE,"p0_image.bin"),"rb").read(); BASE=0x02000000
def word(a):
    off=a-BASE
    if not (0<=off<len(IMG)-4): return None
    return struct.unpack_from("<I", IMG, off)[0]

VECTORS=(0x00000008, 0x02000008)   # 引导镜像的 SVC 向量 + 镜像内的同名位置
def measure(cpu, n):
    per=collections.Counter()
    def hook(uc, address, size, user):
        lr=uc.reg_read(UC_ARM_REG_LR)
        for back in (4, 2, 0):
            w=word(lr-back)
            if w is not None and (w & 0x0F000000)==0x0F000000:
                per[w & 0xFFFFFF]+=1
                return
        per[-1]+=1
    hs=[cpu.mu.hook_add(UC_HOOK_CODE, hook, None, v, v) for v in VECTORS]
    target=cpu.ins+n; entry=cpu.mu.reg_read(UC_ARM_REG_PC); cpu._stop_reason=""
    try: cpu.run(entry=entry, max_ins=target)
    except Exception as e: print("  异常 %r"%(e,))
    for h in hs: cpu.mu.hook_del(h)
    return per

res={}
for label, collapse in (("折叠前", False), ("折叠后", True)):
    cpu,_=profiles.build("P-resume")
    if collapse:
        kp=KeyPad(cpu); kp.press("KEY91"); kp.collapse(2)
    res[label]=measure(cpu, 2_000_000)
    print("%s：svc 号分布（前 10）%s  合计 %d"
          % (label, res[label].most_common(10), sum(res[label].values())))
print()
nums=set(res["折叠前"]) | set(res["折叠后"])
print("%-8s %-8s %-8s" % ("svc#", "折叠前", "折叠后"))
for k in sorted(nums):
    b,a=res["折叠前"][k], res["折叠后"][k]
    flag = "  <== 折叠后消失" if b and not a else ("  <== 新增" if a and not b else "")
    print("%-8d %-8d %-8d%s" % (k,b,a,flag))
