
"""挖出所有 C*Unit / C*Driver 类名与 IO_IZA 的地址上下文。"""
import sys, re, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000

def scan(pat, label, limit=40):
    rx=re.compile(pat)
    seen=collections.OrderedDict()
    for m in rx.finditer(IMG):
        s=m.group().decode("ascii","replace")
        if s not in seen:
            seen[s]=BASE+m.start()
        if len(seen)>=limit: break
    print("=== %s: %d ==="%(label,len(seen)))
    for k,a in seen.items():
        print("  %-42s @0x%08X"%(k,a))
    print("")
    return seen

scan(rb"C[A-Z][A-Za-z0-9]{2,30}Unit", "C*Unit 类名")
scan(rb"C[A-Z][A-Za-z0-9]{2,30}Driver", "C*Driver 类名", 30)

# IO_IZA 上下文
i=IMG.find(b"IO_IZA")
print("=== IO_IZA 附近字符串（0x%08X）==="%(BASE+i-0x40))
chunk=IMG[i-0x80:i+0x200]
for part in chunk.split(b"\x00"):
    if 3 <= len(part):
        try: print("   ", part.decode("ascii"))
        except Exception: pass
