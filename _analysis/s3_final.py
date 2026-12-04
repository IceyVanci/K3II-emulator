
"""s3_final.py —— 出报告用的最终数据：停止现场 / 调用链 / 栈回溯 / 直方图。"""
import sys, json, bisect, collections
sys.path.insert(0, "_analysis")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from s3_analyze_lib import *
import s3_analyze_lib as L

KNOWN = {
    0x026743B0: "lv_main(LV 主循环)", 0x02673390: "LV_init", 0x02672CE0: "LV_ctor",
    0x02662C04: "LVS_bind", 0x026C391C: "wait_all_idle", 0x0213F3D8: "K_block(阻塞原语)",
    0x0213F0C8: "K_signal(发信号)", 0x0213F068: "K_wake(置就绪)", 0x0270BF34: "delay",
    0x0271DC18: "pred(0x20005000)", 0x0254D030: "pred(0x20004800)",
    0x0254D98C: "pred(0x20004900)", 0x024E5B28: "pred(0x20000A80)",
    0x0212AB04: "wait_wrapper->K_block", 0x0212AA98: "wait_wrapper 内",
    0x027A27D0: "blx r3(空函数指针)", 0x027A272C: "0x27A272C(崩溃函数所在)",
    0x021519C8: "上下文保存(stm sp,{r0-r15}^)", 0x02151998: "任务切换",
    0x02151A30: "idle 循环",
}

def name(a):
    if a in KNOWN: return KNOWN[a]
    f = func_of(a)
    return ("函数 %08X" % f) if f else "未知"

def main(tag="20"):
    P, SP, LR, meta = load(tag)
    N = len(P); p1e = meta["marks"]["p1_end"]; p2 = meta["marks"]["p2"]
    R = L.regs if hasattr(L, "regs") else {}
    regs = meta["regs"]
    print("=" * 84)
    print("tag=%s  N(真实指令)=%d  phase1=%d  phase2=%d" % (tag, N, p1e, p2 - p1e))
    print("phase1 stop=%s   phase2 stop=%s" % (meta["stop1"], meta["stop2"]))
    print("=" * 84)

    hist = collections.Counter(P)
    print("\n[A1] 全 trace 热区 TOP50")
    for a, n in hist.most_common(50):
        print("   %08X x%-6d %s" % (a, n, dis1(a)))
    for nm, lo, hi in (("phase1", 0, p1e), ("phase2", p2, N)):
        hh = collections.Counter(P[lo:hi])
        print("\n[A2] %s 热区 TOP15（真实指令 %d）" % (nm, hi - lo))
        for a, n in hh.most_common(15):
            print("   %08X x%-6d %s" % (a, n, dis1(a)))

    first = {}
    for i in range(N):
        a = P[i]
        if a not in first: first[a] = i
    order = sorted(first.items(), key=lambda kv: kv[1])
    print("\n[B] 最后 200 个不同 PC（按首次出现顺序）  首现idx  PC       首现时LR   首现时SP   指令")
    for a, i in order[-200:]:
        print("   %-8d %08X  %08X  %08X  %s" % (i, a, LR[i], SP[i], dis1(a)))

    print("\n[C] 停止瞬间寄存器现场")
    print("   " + "  ".join("%s=%08X" % (k, v) for k, v in regs.items()))
    print("   PC=0x%08X 落在 %s" % (regs["pc"], name(regs["pc"])))
    print("   LR=0x%08X → 返回点 %08X 落在 %s" % (regs["lr"], regs["lr"] - 4, name(regs["lr"])))
    st = bytes.fromhex(meta["stack"])
    print("   栈内存 SP=0x%08X 起 0x%02X 字节（*=值是 BL 调用点的返回地址）:" % (regs["sp"], len(st)))
    for i in range(0, len(st), 16):
        ws = [int.from_bytes(st[i + j:i + j + 4], "little") for j in range(0, 16, 4)]
        mk = ""
        for w in ws:
            if w in CSITES: mk += "C"           # 本身是调用点
            elif (w - 4) in CSITES: mk += "*"   # 是某调用的返回地址
            elif BASE <= w < BASE + len(IMG): mk += "."
            else: mk += " "
        print("     %08X: %s  [%s]" % (regs["sp"] + i, " ".join("%08X" % w for w in ws), mk))

    # 活动调用链
    occ = collections.defaultdict(list)
    for i, a in enumerate(P): occ[a].append(i)
    callidx = [i for i, a in enumerate(P) if a in CSITES]
    def has_ret(callsite, j, cur):
        lst = occ.get(callsite + 4)
        if not lst: return False
        k = bisect.bisect_right(lst, cur) - 1
        return k >= 0 and lst[k] > j
    print("\n[D] 停止点的活动调用链（回推：找「至今未返回」的 BL）")
    cur = N - 1
    for depth in range(12):
        found = None
        for j in reversed(callidx):
            if j > cur: continue
            if not has_ret(P[j], j, cur): found = j; break
            if cur - j > 400000: break
        if found is None:
            print("   -- 到顶（cur=%d，无更多未返回的 BL）" % cur); break
        cs = P[found]; tgt = CSITES[cs]
        print("   帧%-2d 调用点 %08X(%s)  目标 %08X(%s)  返回地址 %08X  sp=%08X  [idx %d]"
              % (depth, cs, name(cs), tgt, name(tgt), cs + 4, SP[found], found))
        cur = found - 1

    print("\n[D2] 停止前最后 40 条执行（PC / SP / LR / 指令）")
    for i in range(max(p2, N - 40), N):
        print("   #%-7d %08X sp=%08X lr=%08X  %s" % (i, P[i], SP[i], LR[i], dis1(P[i])))

    print("\n[E] 内核原语调用（阻塞原语 0x0213F3D8 全表，r0=TCB r1=等待对象 r2=超时）")
    seen = []
    for e in meta["events"]:
        if e[4] == 0x0213F3D8:
            seen.append(e)
    for e in seen[:30]:
        print("   #%-7d p%d lr=%08X r0=%08X r1=%08X r2=%08X r3=%08X %s"
              % (e[0], e[2], e[5], e[6], e[7], e[8], e[9], "  <<< LV" if e[6] == 0x409FBFC8 else ""))
    print("   合计 %d 次；其中 r0=LV TCB 的 %d 次" % (len(seen), sum(1 for e in seen if e[6] == 0x409FBFC8)))

    print("\n[F] TCB+0x3B/0x4C 写事件（LV=0x409FBFC8）")
    for k in meta["kwrites"]:
        if k[3] in (0x409FC003, 0x409FC014, 0x40A02B28, 0x40A02B2C):
            print("   #%-7d p%d pc=%08X addr=%08X val=%08X  %s" % (k[0], k[1], k[2], k[3], k[5], dis1(k[2])))
    return P, SP, LR, meta

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "20")
