
import sys, json, collections
sys.path.insert(0, "_analysis")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from s3_analyze_lib import *
TB = 0x409FBFC8
for tag in ("20_vt2_8",):
    P, SP, LR, meta = load(tag)
    N=len(P); p2=meta["marks"]["p2"]
    print("=== tag=%s N=%d p1=%d p2=%d stop1=%s stop2=%s" % (tag,N,meta["marks"]["p1_end"],p2,meta["stop1"],meta["stop2"]))
    ev = meta["events"]
    print("事件总数=%d（phase2 %d）" % (len(ev), sum(1 for e in ev if e[2]==2)))
    print("\n-- 所有 K_block(0x0213F3D8) 调用，标注是否 LV --")
    for e in ev:
        if e[4]==0x0213F3D8:
            print("   #%-8d p%d lr=%08X r0=%08X r1=%08X r2=%08X r3=%08X%s" % (e[0],e[2],e[5],e[6],e[7],e[8],e[9], "  <<<LV" if e[6]==TB else ""))
    print("\n-- 0x026C391C 命中:", sum(1 for i in range(N) if P[i]==0x026C391C))
    # LV 段
    def intervals(lo,hi,thr=64):
        out=[];s=None;prev=None
        for i in range(p2,N):
            ok = lo<=SP[i]<hi
            if ok:
                if s is None: s=i
                prev=i
            else:
                if s is not None and i-prev>thr: out.append((s,prev)); s=None
        if s is not None: out.append((s,prev))
        return out
    iv = intervals(0x7EA88000,0x7EA89000)
    print("\n-- LV 阶段(phase2) 执行段:", iv)
    # 0x026Cxxxx 与 0x0267xxxx 覆盖
    for lo,hi,name in ((0x02670000,0x02680000,"LV 0x267"),(0x026C0000,0x026D0000,"成像 0x26C")):
        idx=[i for i in range(p2,N) if lo<=P[i]<hi]
        print("   %s 命中 %d 条" % (name,len(idx)))
    # 事件里的关键函数统计
    c=collections.Counter(e[3] for e in ev if e[2]==2)
    print("\n-- phase2 关键函数命中:", dict(c))
    # 最后 40 条事件
    print("\n-- phase2 最后 30 条事件 --")
    for e in [x for x in ev if x[2]==2][-30:]:
        print("   #%-8d %-14s pc=%08X lr=%08X r0=%08X r1=%08X r2=%08X r3=%08X" % (e[0],e[3],e[4],e[5],e[6],e[7],e[8],e[9]))
