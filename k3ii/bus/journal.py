"""访问日记。

设计目标（来自 GFX 项目的经验）：日记必须能独立回答三个问题——
这个地址是谁、为什么被拒绝、当时 PC 在哪。

确定性要求：不写时间戳、不加随机字段；同一镜像 + 同一参数必须产生逐字节相同的输出。
"""

import json
from dataclasses import asdict, dataclass

READ, WRITE, FETCH = "R", "W", "F"


@dataclass(frozen=True)
class Record:
    seq: int
    ins: int          # 触发时的已执行指令数
    pc: int
    kind: str         # R / W / F
    addr: int
    size: int
    value: int
    region: str       # 设备名，或 "UNMAPPED"
    reason: str       # ok / strict-reject / discovery-fill / relaxed-fill


class Journal:
    def __init__(self) -> None:
        self.records: list = []
        # 快照恢复后要接着原来的序号编号，否则 seq 会与「不恢复直跑」对不上，
        # 而确定性验收正是逐字段比对（见 engine/snapshot.py）。
        self.start_seq = 0

    def add(self, **kw) -> Record:
        rec = Record(seq=self.start_seq + len(self.records), **kw)
        self.records.append(rec)
        return rec

    def write_jsonl(self, path: str) -> None:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            for rec in self.records:
                d = asdict(rec)
                for k in ("pc", "addr", "value"):
                    d[k] = "0x%08X" % d[k]
                fh.write(json.dumps(d, sort_keys=True, ensure_ascii=False) + "\n")

    def summary(self) -> str:
        by_region, by_reason = {}, {}
        for r in self.records:
            by_region[r.region] = by_region.get(r.region, 0) + 1
            by_reason[r.reason] = by_reason.get(r.reason, 0) + 1
        lines = ["日记条目 %d" % len(self.records), "", "按 region:"]
        for k, v in sorted(by_region.items(), key=lambda kv: -kv[1]):
            lines.append("  %-24s %d" % (k, v))
        lines += ["", "按 reason:"]
        for k, v in sorted(by_reason.items(), key=lambda kv: -kv[1]):
            lines.append("  %-24s %d" % (k, v))
        lines += ["", "首个 UNMAPPED 访问:"]
        for r in self.records:
            if r.region == "UNMAPPED":
                lines.append("  #%d ins=%d %s 0x%08X size=%d pc=0x%08X"
                             % (r.seq, r.ins, r.kind, r.addr, r.size, r.pc))
                break
        return "\n".join(lines)
