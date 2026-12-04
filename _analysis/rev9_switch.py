
"""定位 CSwitchService 等类名的引用，找真正的按键路径。"""
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def find_str(s):
    b=s.encode(); out=[]; i=0
    while True:
        j=IMG.find(b,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out
names=["CSwitchService","CSwitchInformationService","ISwitch","INotifySwitch",
       "HandleSwitchDown","HandleSwitchUp","CMatrixSwitchService","CSwitchInformation",
       "KeyEmulate","AnyKey","SharedKey","CSwitchServiceFactory"]
for n in names:
    a=find_str(n)
    print("%-28s 地址: %s"%(n, ", ".join("0x%08X"%x for x in a[:3]) or "未找到"))
print("")
# 找指向这些字符串的指针（绝对地址表）
print("=== 指向这些字符串的 4 字节指针 ===")
addrs={}
for n in names:
    for a in find_str(n): addrs[a]=n
for a,n in list(addrs.items())[:12]:
    nd=struct.pack("<I",a); out=[]; i=0
    while True:
        j=IMG.find(nd,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    if out:
        print("  %-28s (0x%08X) <- %s"%(n,a,", ".join("0x%08X"%x for x in out[:4])))
