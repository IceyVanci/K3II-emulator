
# -*- coding: utf-8 -*-
"""m14_r08_closure —— R08：从 96 个任务入口做**静态调用闭包**，看界面站点是否可达。

判据（v12.0 §3.1 R08）：给出「在/不在 + 访问了多少函数 + 间接调用上界」。
方法：prologue 扫全镜像取函数起点 → 对每个函数解码到 ret 为止 → 收集 bl 目标 → BFS。
局限（必须一起报）：bx/blx 寄存器目标不解析（计入 unknown_edges），只走 bl 直连。
"""
import os, sys, struct, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from capstone import *
from k3ii.engine import snapshot as S

IMG=open(os.path.join(HERE,"p0_image.bin"),"rb").read(); BASE=0x02000000; N=len(IMG)
SNAP=os.path.join(ROOT,"_checkpoints","boot.k3s")
md=Cs(CS_ARCH_ARM, CS_MODE_ARM)

print("=== 1. 取 96 个 TCB 的入口 ===")
cpu,_=S.restore(IMG, S.read(SNAP), mode="strict", with_devices=True)
mu=cpu.mu
TB,ST=0x409F8008,0xF0
def u32(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,4)),"little")
    except Exception: return None
def u8(a):
    try: return int.from_bytes(bytes(mu.mem_read(a,1)),"little")
    except Exception: return None
entries={}
states=collections.Counter()
for s in range(96):
    b=TB+s*ST
    tid=u32(b+0x08)
    if tid is None: break
    ctx=u32(b+0x0C); st=u8(b+0x3B)
    states[st]+=1
    if ctx:
        e=u32(ctx)
        if e: entries.setdefault(e, []).append(s)
print("TCB 槽位有内容的：%d，状态分布 %s" % (sum(states.values()), dict(sorted(states.items()))))
print("不同入口数：%d" % len(entries))
print("入口样本：", " ".join("0x%08X"%e for e in list(entries)[:8]))

print()
print("=== 2. 扫函数起点 ===")
PRO=set()
for a in range(0x02000000, 0x02000000+N-4, 4):
    w=struct.unpack_from("<I", IMG, a-BASE)[0]
    if (w & 0xFFFF4000)==0xE92D4000:
        PRO.add(a)
PRO_SORTED=sorted(PRO)
import bisect
def enclosing(a):
    i=bisect.bisect_right(PRO_SORTED, a)-1
    return PRO_SORTED[i] if i>=0 and a-PRO_SORTED[i] < 0x2000 else None
print("push{...,lr} 站点：%d" % len(PRO))

WATCH={0x0282AC54:"draw_string（固件文本渲染）",
       0x0282A940:"glyph_blit（字形点绘）",
       0x02752FA4:"present shell", 0x02752074:"present body",
       0x02795764:"commit wrapper",
       0x024B73C0:"api_upload", 0x024F41A8:"drv_upload",
       0x024F4D14:"layer_upload（层上传）",
       0x0209C02C:"key poll（矩阵采样入口）",
       0x0209C720:"keypad collapse（折叠）"}

print()
print("=== 3. 静态闭包（只走 bl）===")
visited=set(); indirect=0; edges=0
queue=collections.deque()
for e in entries:
    # 任务入口本身就是函数起点（不要再用 prologue 近似去回退它）
    queue.append(e if e >= 0x02000000 else e)
LIMIT_BYTES=0x1000
while queue:
    fn=queue.popleft()
    if fn in visited: continue
    visited.add(fn)
    try:
        code=bytes(IMG[fn-BASE:fn-BASE+LIMIT_BYTES])
    except Exception:
        continue
    for ins in md.disasm(code, fn):
        m=ins.mnemonic
        if m in ("pop",) and "pc" in ins.op_str: break
        if m=="bx" and ins.op_str=="lr": break
        if m=="bl" and ins.op_str.startswith("#"):
            try: tgt=int(ins.op_str[1:],16)
            except ValueError: continue
            edges+=1
            g=enclosing(tgt)
            if g is not None and g not in visited:
                queue.append(g)
        elif m=="b" and ins.op_str.startswith("#"):
            # 尾调用/同函数内前向跳转：目标在同一函数窗口内就当作边处理
            try: tgt=int(ins.op_str[1:],16)
            except ValueError: continue
            if fn <= tgt < fn+LIMIT_BYTES and tgt != ins.address:
                edges+=1
                g=enclosing(tgt)
                if g is not None and g not in visited:
                    queue.append(g)
        elif m in ("blx", "bx"):
            indirect+=1
print("访问到的函数数：%d，直连 bl 边：%d，间接调用点（未解析）：%d"
      % (len(visited), edges, indirect))

print()
print("=== 4. 界面站点是否在闭包内 ===")
hit=0
for addr,name in WATCH.items():
    f=enclosing(addr)
    inside = f in visited
    print("  %-30s 0x%08X  所属函数 0x%08X  %s" % (name, addr, f or 0, "在闭包内" if inside else "**不在闭包内**"))
    hit += 1 if inside else 0
print()
print("结论：%d/%d 个界面站点在「96 个任务入口的 bl 静态闭包」内。" % (hit, len(WATCH)))
print("（局限：blx/bx 间接目标未解析，共 %d 个站点；这是本结论的未知上界。）" % indirect)
