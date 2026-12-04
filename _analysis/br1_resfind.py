
import sys, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000; N=len(IMG)
def find_val(v):
    out=[]; nd=struct.pack("<I",v); i=0
    while True:
        j=IMG.find(nd,i)
        if j<0: break
        out.append(BASE+j); i=j+1
    return out
for v,name in [(0x00037200,"226,816"),(0x0018ED00,"1,633,536"),(0x00062700,"403,200"),
               (0x0001CF80,"118,656")]:
    s=find_val(v)
    print("值 0x%08X (%s) 出现 %d 处: %s"%(v,name,len(s),", ".join("0x%08X"%x for x in s[:8])))
print("")
print("=== 0x028C41E0-0x028C4280 按 4 字节读 ===")
for a in range(0x028C41E0,0x028C4280,4):
    o=a-BASE
    v=struct.unpack_from("<I",IMG,o)[0]
    txt=""
    if v and 0x02A00000<=v<0x03010000:
        seg=IMG[v-BASE:v-BASE+32]; e=seg.find(b"\x00")
        if e<0: e=32
        if e>=4 and all(32<=x<127 for x in seg[:e]): txt="  → \"%s\""%seg[:e].decode("ascii","replace")
    print("   0x%08X = 0x%08X%s"%(a,v,txt))
