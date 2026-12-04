
import json
path="k3ii/board/k3ii.json"
d=json.load(open(path,encoding="utf-8"))
notes={
 "blkfff45":"20M 处仍未被访问（该块首触在第 11.25 亿条指令处）",
 "blkfff6":"20M 处仍未被访问（首触在第 11.24 亿条指令处）",
 "blk20a8":"20M 处仍未被访问；首次写入出现在第 11.24 亿条指令附近",
 "hdmi":"20M 处仍未被访问（与 hdmi 相关的最早引用在更晚的阶段）",
}
n=0
for e in d["devices"]:
    name=e.get("name")
    if name in notes:
        if notes[name] not in e["unknowns"]:
            e["unknowns"].append(notes[name]); n+=1
    # 只写不读的设备补一条
    if name in ("padcfg","sys0","sys1"):
        t="在整个 20M 条指令里只出现写、没有读，说明它不是状态轮询对象"
        if t not in e["unknowns"]:
            e["unknowns"].append(t); n+=1
open(path,"w",encoding="utf-8",newline="\n").write(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
print("补充 unknowns 条目:", n)
