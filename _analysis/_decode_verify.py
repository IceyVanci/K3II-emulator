
import pathlib, re
p = pathlib.Path(r"F:\gfx100s-emulator\pentax\_analysis\wrap_verify.txt")
raw = p.read_bytes()
print("size", len(raw))
for enc in ("utf-8", "utf-16-le", "gbk"):
    txt = raw.decode(enc, errors="replace")
    txt = txt.replace("\x00", "")
    marks = re.findall(r"EXIT=(\d+) T0=([0-9:]+) T1=([0-9:]+)", txt)
    fails = re.findall(r"\[FAIL\]", txt)
    oks = re.findall(r"\[OK", txt)
    print(enc, "| marks:", marks, "| FAIL:", len(fails), "| OK:", len(oks))
    if marks:
        tail = [l for l in txt.splitlines() if l.strip()][-3:]
        for l in tail:
            print("   tail:", l[:140])
