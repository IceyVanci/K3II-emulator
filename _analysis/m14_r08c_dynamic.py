
# -*- coding: utf-8 -*-
"""m14_r08c —— R08（动态入口版）：hook 调度切换例程，收集**真正被派发**的任务入口，
再做静态 bl 闭包，看 10 个界面站点是否可达。"""
import os, sys, struct, collections, bisect
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
for p in (ROOT,HERE):
    if p not in sys.path: sys.path.insert(0,p)
import profiles
from capstone import *
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
                               UC_ARM_REG_PC, UC_ARM_REG_LR)

SWITCH=0x0213EE98
IMG=open(os.path.join(HERE,"p0_image.bin"),"rb").read(); BASE=0x02000000
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)

# ---- 1. 动态收集 ----
cpu,prof=profiles.build("P-resume")
mu=cpu.mu
seen=collections.Counter(); cand=collections.Counter()
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),"little")
    except Exception: return None
def hook(uc, address, size, user):
    r0=uc.reg_read(UC_ARM_REG_R0)
    for off in (0, 8, 0x0C):
        v=u32((r0 or 0)+off)
        if v and 0x02000000 <= v < 0x03000000:
            cand[(off,v)]+=1
    seen[r0]+=1
h=cpu.mu.hook_add(UC_HOOK_CODE, hook, None, SWITCH, SWITCH)
N=20_000_000
entry_pc=cpu.mu.reg_read(UC_ARM_REG_PC)
target=cpu.ins+N
cpu._stop_reason=""
try:
    cpu.run(entry=entry_pc, max_ins=target)
except Exception as e:
    print("运行异常：%r" % (e,))
cpu.mu.hook_del(h)
print("=== 1. 切换例程 0x%08X 命中 %d 次（窗口 %d 条）===" % (SWITCH, sum(seen.values()), cpu.ins-(target-N)))
print("不同的 r0（任务对象）数：%d" % len(seen))
for off in (0,8,0x0C):
    vals=[(v,c) for (o,v),c in cand.items() if o==off]
    print("  [r0+0x%02X] 代码样候选 %d 个：%s" % (off, len(vals),
          " ".join("0x%08X×%d"%(v,c) for v,c in sorted(vals, key=lambda x:-x[1])[:8])))

# ---- 2. 静态闭包 ----
PRO=set()
for a in range(0x02000000, 0x02000000+len(IMG)-4, 4):
    w=struct.unpack_from("<I", IMG, a-BASE)[0]
    if (w & 0xFFFF4000)==0xE92D4000:
        PRO.add(a)
PRO_S=sorted(PRO)
def enclosing(a):
    i=bisect.bisect_right(PRO_S,a)-1
    return PRO_S[i] if i>=0 and a-PRO_S[i]<0x2000 else None

def closure(starts):
    visited=set(); indirect=0; edges=0
    q=collections.deque()
    for s in starts:
        f=enclosing(s) or s
        q.append(f)
    while q:
        fn=q.popleft()
        if fn in visited: continue
        visited.add(fn)
        if not (0x02000000 <= fn < 0x02000000+len(IMG)): continue
        try: code=bytes(IMG[fn-BASE:fn-BASE+0x1000])
        except Exception: continue
        for ins in md.disasm(code, fn):
            m=ins.mnemonic
            if m=="pop" and "pc" in ins.op_str: break
            if m=="bx" and ins.op_str=="lr": break
            if m=="bl" and ins.op_str.startswith("#"):
                try: t=int(ins.op_str[1:],16)
                except ValueError: continue
                edges+=1
                g=enclosing(t)
                if g is not None and g not in visited: q.append(g)
            elif m=="b" and ins.op_str.startswith("#"):
                try: t=int(ins.op_str[1:],16)
                except ValueError: continue
                if fn<=t<fn+0x1000 and t!=ins.address:
                    edges+=1
                    g=enclosing(t)
                    if g is not None and g not in visited: q.append(g)
            elif m in ("blx","bx"):
                indirect+=1
    return visited, edges, indirect

WATCH={0x0282AC54:"draw_string", 0x0282A940:"glyph_blit", 0x02752FA4:"present shell",
       0x02752074:"present body", 0x02795764:"commit wrapper", 0x024B73C0:"api_upload",
       0x024F41A8:"drv_upload", 0x024F4D14:"layer_upload", 0x0209C02C:"key poll",
       0x0209C720:"keypad collapse"}

print()
print("=== 2. 按动态入口做静态闭包 ===")
best=None
for off in (0,8,0x0C):
    starts=[v for (o,v),c in cand.items() if o==off]
    if not starts: continue
    vis,edges,ind=closure(starts)
    inside=[name for a,name in WATCH.items() if (enclosing(a) or a) in vis]
    print("入口取 [r0+0x%02X]：起点 %d 个 → 闭包函数 %d 个，bl 边 %d，间接点 %d；界面站点命中 %d 个 %s"
          % (off, len(starts), len(vis), edges, ind, len(inside), inside))
    if best is None or len(vis)>len(best[1]): best=(off,vis,edges,ind)
if best:
    off,vis,edges,ind=best
    print()
    print("最大闭包（[r0+0x%02X]，%d 个函数）逐个核对：" % (off,len(vis)))
    for a,name in WATCH.items():
        f=enclosing(a) or a
        print("   %-18s 0x%08X  函数 0x%08X  %s" % (name,a,f,"在闭包内" if f in vis else "**不在**"))
    # 覆盖了哪些区域
    zones=collections.Counter((f>>16)<<16 for f in vis)
    print("闭包覆盖的 64 KiB 区段（前 10）：", " ".join("0x%06X×%d"%(z,c) for z,c in zones.most_common(10)))
