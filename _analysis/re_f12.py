
import json
G=json.load(open('_analysis/re_f9_getters.json',encoding='utf-8'))
print("== 只读(R)状态寄存器 ==")
for k,v in sorted(G.items(), key=lambda kv: min(kv[1]["addrs"])):
    if v["rw"]=="R":
        print("  %08X addr=%s callers=%s field=%s"%(int(k,16),
          ",".join("%08X"%a for a in v["addrs"]), ",".join("%08X"%c for c in v["callers"]),
          ";".join(v["field"][:4])))
