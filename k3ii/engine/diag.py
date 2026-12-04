"""停住原因诊断（P3 的产出，P4/P5 全靠它才有反馈回路）。

问题：固件停下来有两种完全不同的原因，但表面上都是「不走了」——
  A. 撞到未建模的地址（strict 模式会记 journal，好办）
  B. 在等一个永远不变的值（journal 安静，什么也不报）
B 才是真正吃时间的那种。所以这里把「最近执行了什么」和「最近读了什么」都留下来：
  * tail_pc   ：最近 256 条指令的地址 —— 能看出是不是原地打转、打转在哪几条指令
  * tail_reads：最近 512 次读的 (地址, 值) —— 关键是「值有没有变过」

判据必须诚实：distinct_values == 1 只能说明「这段时间里它没变」，
不等于「它永远不会变」。所以报告里写的是「疑似死等」，并给出地址、设备归属、
出现次数和观测到的取值集合，让人自己判断。
"""

import collections


def loop_pcs(cpu, top=6):
    """最近执行窗口里最热的几条指令地址（死等循环通常只有 2~4 条）。"""
    c = collections.Counter(cpu.tail_pc)
    return [{"pc": "0x%08X" % p, "n": n} for p, n in c.most_common(top)]


def tail_reads(cpu, top=6):
    return cpu.router.tail_reads(top)


def classify(cpu, stats):
    """把「不走了」归到 A/B 两类之一，并说明依据。"""
    if stats["stop_reason"] == "strict-unknown-access":
        last = cpu.journal.records[-1] if cpu.journal.records else None
        return {
            "kind": "unknown-access",
            "detail": ("%s 0x%08X size=%d pc=0x%08X"
                       % (last.kind, last.addr, last.size, last.pc)) if last else "?",
        }
    if stats["stop_reason"] != "max-instructions":
        return {"kind": stats["stop_reason"], "detail": stats.get("error") or ""}

    reads = [r for r in tail_reads(cpu, 12) if r["is_poll_candidate"]]
    pcs = loop_pcs(cpu)
    tight = pcs and pcs[0]["n"] >= 64      # 256 条窗口里出现 64 次以上 = 几乎全是它
    if reads and reads[0]["distinct_values"] == 1:
        return {
            "kind": "suspected-poll",
            "detail": ("读 0x%s 共 %d 次、值恒 0x%s（设备 %s）；%s"
                       % (reads[0]["addr"][2:], reads[0]["n"],
                          reads[0]["values"][0][2:], reads[0]["device"],
                          "循环体很紧，基本可以确定卡在这里" if tight
                          else "循环不紧，可能只是刚好在等，需配合 tail_pc 判断")),
            "addr": reads[0]["addr"],
            "device": reads[0]["device"],
            "loop": pcs,
        }
    return {"kind": "running", "detail": "预算用完但没有可疑的恒值读；加大 --max-ins 再看",
            "loop": pcs}


def report(cpu, stats) -> dict:
    return {
        "classify": classify(cpu, stats),
        "loop_pcs": loop_pcs(cpu),
        "tail_reads": tail_reads(cpu),
        "journal_tail": [
            {"seq": r.seq, "ins": r.ins, "kind": r.kind, "addr": "0x%08X" % r.addr,
             "size": r.size, "pc": "0x%08X" % r.pc, "reason": r.reason,
             "region": r.region}
            for r in cpu.journal.records[-6:]
        ],
        "progress": progress_marks(cpu),
    }


def progress_marks(cpu):
    """每次 stop 都记一个 (指令数, journal 条数) 刻度；这里只是把它读出来。"""
    return [{"ins": i, "journal": j} for i, j in cpu.journal_marks]
