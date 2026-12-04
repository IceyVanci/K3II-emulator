
import sys, json, pathlib, re, collections
sys.path.insert(0, ".")
b = json.load(open("k3ii/board/k3ii.json", encoding="utf-8"))
print("devices:", len(b["devices"]))
drv = collections.Counter(d["driver"] for d in b["devices"])
print("by driver:", dict(drv))
ev = sum(1 for d in b["devices"] if d.get("evidence"))
print("devices with evidence:", ev)
h = sum(len(re.findall(r"H-[A-Z0-9-]+", d.get("evidence", ""))) for d in b["devices"])
print("named hypotheses in board:", h)

# 代码规模
py = list(pathlib.Path("k3ii").rglob("*.py"))
tot = sum(len(p.read_text(encoding="utf-8").splitlines()) for p in py)
print("k3ii py files:", len(py), "lines:", tot)
ts = list(pathlib.Path("tests").rglob("*.py"))
print("test files:", len(ts), "lines:", sum(len(p.read_text(encoding='utf-8').splitlines()) for p in ts))
print("docs:", len(list(pathlib.Path("docs").glob("*.md"))), " analysis reports:", len(list(pathlib.Path("_analysis").glob("*.md"))))
