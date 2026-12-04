
import sys, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d=json.load(open("_analysis/display_regs.json",encoding="utf-8"))
want={0x20800618,0x20800620,0x20800420,0x20800560,0x20800564,0x20800568,0x2080056C,
      0x20800570,0x20800574,0x20800578,0x20800404,0x20800500,0x20800514,0x2080060C}
def norm(k):
    try: return int(k,16)
    except Exception: return None
items = d.items() if isinstance(d,dict) else [(x.get("addr"),x) for x in d]
print("display_regs.json 条目数:",len(d) if isinstance(d,dict) else len(d))
for k,v in items:
    a=norm(k) if isinstance(k,str) else k
    if a in want:
        print("0x%08X -> %s"%(a, str(v)[:200]))
print("")
print("全部键的前 10 个:", list(d.keys())[:10] if isinstance(d,dict) else "list")
