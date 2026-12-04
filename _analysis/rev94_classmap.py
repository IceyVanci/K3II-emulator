
"""解析 0x020D1074 起的 RTTI 类名表，导出完整类清单。

格式：<十进制长度><名字>\\0，例如 "11CLensDriver\\0"。
"""
import sys, re, io
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000
START=0x020D1074
TICK=chr(96)
off=START-BASE
names=[]
pos=off
end=min(len(IMG), off+0x4000)
while pos < end:
    m=re.match(rb"(\d{1,2})([A-Za-z_][A-Za-z0-9_]*)", IMG[pos:pos+80])
    if not m:
        break
    n=int(m.group(1))
    nm=m.group(2).decode("ascii")
    if len(nm)!=n:
        break
    names.append((BASE+pos, nm))
    pos += m.end()
    while pos < end and IMG[pos]==0:
        pos += 1

print("解析到 %d 个类名（起始 0x%08X）"%(len(names), START))
print("")

groups = [
    ("驱动层 Driver", lambda n: n.endswith("Driver")),
    ("图像处理 CPro*Unit", lambda n: ("CPro" in n) and n.endswith("Unit")),
    ("服务/管理器", lambda n: n.endswith("Service") or n.endswith("Manager")),
    ("任务/线程", lambda n: n.endswith("Task")),
    ("界面/开关/旋钮", lambda n: ("Switch" in n) or ("Dial" in n) or ("Mode" in n)),
    ("信息结构", lambda n: n.endswith("Info")),
    ("接口 I*", lambda n: re.match(r"^I[A-Z]", n) is not None),
]
used=set()
lines=[]
for label, pred in groups:
    hit=[(a,n) for a,n in names if pred(n)]
    if not hit: continue
    lines.append("### %s（%d 个）"%(label,len(hit)))
    lines.append("")
    for a,n in hit:
        lines.append("| " + TICK + n + TICK + " | 0x%08X |"%(a))
        used.add(n)
    lines.append("")
rest=[(a,n) for a,n in names if n not in used]
lines.append("### 其它（%d 个）"%len(rest))
lines.append("")
for a,n in rest:
    lines.append("| " + TICK + n + TICK + " | 0x%08X |"%(a))
lines.append("")

text = "\n".join(lines)
io.open("_analysis/_classmap.md","w",encoding="utf-8",newline="\n").write(text)
print("已写 _analysis/_classmap.md（%d 字节）"%len(text.encode("utf-8")))
print("")
print("=== 全部类名 ===")
for a,n in names:
    print("  %-34s 0x%08X"%(n,a))
