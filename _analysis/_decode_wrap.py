
import pathlib, re
p = pathlib.Path(r"F:\gfx100s-emulator\pentax\_analysis\wrap_pytest.txt")
raw = p.read_bytes()
print("size", len(raw))
for enc in ("utf-8", "utf-16-le", "gbk"):
    try:
        txt = raw.decode(enc, errors="replace")
    except Exception as e:
        txt = "<%r>" % e
    m = re.search(r"EXIT=(\d+) T0=([0-9:]+) T1=([0-9:]+)", txt)
    print(enc, "->", m.groups() if m else "no marker", "| tail:", repr(txt[-120:]))
