
"""decode_ui.py —— PENTAX K-3 II 界面文本库解码器（规则最终版）。

编码规则（由 0x02E4B000 语种表直接验证）：
  对每个字符 c：
     首字符          : 存 = c - 0x1E      （解码 c = 存 + 0x1E）
     其余 c >= 0x40  : 存 = c + 2         （解码 c = 存 - 2）
     其余 c <  0x40  : 存 = c - 0x1E      （解码 c = 存 + 0x1E，即存 <= 0x21）
  串以 0x00 结尾。
  推出来的证据：'N' -> 0x30、'O' -> 0x51、' ' -> 0x02、'-' -> 0x0F、'Y' -> 0x5B，
  全部吻合；重音字母使用自定义位置（例如 0x7C 表示 É）。
"""
import sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
IMG=open("_analysis/p0_image.bin","rb").read()
BASE=0x02000000

ACCENT = {0x7C:"É", 0x7D:"È", 0x7B:"À", 0x7E:"Ç", 0x09:"É"}

def dec_byte(b: int, first: bool) -> str:
    if first:
        v = (b + 0x1E) & 0xFF
    elif b <= 0x21:
        v = (b + 0x1E) & 0xFF
    else:
        v = (b - 2) & 0xFF
    if v in ACCENT: return ACCENT[v]
    if 0x20 <= v < 0x7F: return chr(v)
    return "?"

def dec1(s: bytes) -> str:
    if not s: return ""
    return dec_byte(s[0], True) + "".join(dec_byte(c, False) for c in s[1:])

LANGS = [
    ("FR","Français",  0x02DE5E88, 0x02DEB09E),
    ("DE","Deutsch",   0x02DEB09E, 0x02DF0048),
    ("ES","Español",   0x02DF0048, 0x02DF5733),
    ("PT","Português", 0x02DF5733, 0x02DFAE52),
    ("IT","Italiano",  0x02DFAE52, 0x02DFFB3A),
    ("SV","Svenska",   0x02DFFB3A, 0x02E04B73),
    ("NL","Nederlands",0x02E04B73, 0x02E099F7),
    ("??","(未识别8)", 0x02E099F7, 0x02E1549E),
    ("DA","Dansk",     0x02E1549E, 0x02E1A1CF),
    ("FI","Suomi",     0x02E1A1CF, 0x02E1F082),
    ("PL","Polski",    0x02E1F082, 0x02E245FD),
    ("??","(未识别12)",0x02E245FD, 0x02E293F6),
    ("??","(未识别13)",0x02E293F6, 0x02E2E702),
    ("??","(未识别14)",0x02E2E702, 0x02E33598),
    ("??","(未识别15)",0x02E33598, 0x02E38F53),
    ("??","(未识别16)",0x02E38F53, 0x02E50217),
    ("EN","English",   0x02E50217, 0x02E5A000),
]

def extract(lo, hi):
    seg=IMG[lo-BASE:hi-BASE]
    out=[]; i=0
    while i < len(seg):
        j=seg.find(b"\x00", i)
        if j<0: j=len(seg)
        s=seg[i:j]
        if 2<=len(s)<=90:
            t=dec1(s)
            if re.fullmatch(r"[A-Za-z][A-Za-z '()\-\.&/0-9,:%ÉÈÀÇ]{1,}", t):
                out.append((lo+i, t))
        i=j+1
    return out

if __name__=="__main__":
    total=0
    with open("_analysis/ui_strings_all.txt","w",encoding="utf-8") as f:
        f.write("# PENTAX K-3 II 界面文本库\n# 编码：首字符 -0x1E，其余 >=0x40 的字符 +2、<0x40 的 -0x1E；已还原\n\n")
        for code,name,lo,hi in LANGS:
            rows=extract(lo,hi); total+=len(rows)
            print("%-3s %-12s 0x%08X-0x%08X %4d 条  例: %s"%(code,name,lo,hi,len(rows)," | ".join(t for _,t in rows[:3])))
            f.write("===== %s (%s) 0x%08X-0x%08X  %d 条 =====\n"%(code,name,lo,hi,len(rows)))
            for a,t in rows: f.write("0x%08X  %s\n"%(a,t))
            f.write("\n")
    print("")
    print("合计 %d 条 -> _analysis/ui_strings_all.txt"%total)
