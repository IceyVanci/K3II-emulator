"""journal summary：把 JSONL 日记聚合成可读结论。"""

import argparse
import collections
import json
import sys


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="journal")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("summary")
    s.add_argument("path")
    s.add_argument("--top", type=int, default=20)
    args = ap.parse_args(argv)

    rows = [json.loads(line) for line in open(args.path, encoding="utf-8") if line.strip()]
    by_region = collections.Counter(r["region"] for r in rows)
    by_reason = collections.Counter(r["reason"] for r in rows)
    first = collections.OrderedDict()
    for r in rows:
        if r["region"] == "UNMAPPED":
            page = int(r["addr"], 16) & ~0xFFF
            if page not in first:
                first[page] = (r["ins"], r["kind"], r["addr"], r["pc"])

    print("日记条目 %d" % len(rows))
    print("按 region: " + ", ".join("%s=%d" % kv for kv in by_region.most_common()))
    print("按 reason: " + ", ".join("%s=%d" % kv for kv in by_reason.most_common()))
    print("")
    print("首次接触的页（按时间序，前 %d）:" % args.top)
    for page, (ins, kind, addr, pc) in list(first.items())[:args.top]:
        print("  #%-8d 0x%08X  首次 0x%08X (%s)  pc=%s" % (ins, page, int(addr, 16), kind, pc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
