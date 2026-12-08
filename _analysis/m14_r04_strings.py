
# -*- coding: utf-8 -*-
import io, re, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
rows=[]; cur=None; per={}
for ln in io.open("_analysis/ui_strings_all.txt", encoding="utf-8", errors="replace"):
    ln=ln.rstrip("\n")
    if ln.startswith("====="):
        cur=ln; continue
    if cur is None: continue
    key=cur.split()[1] if len(cur.split())>1 else cur
    per[key]=per.get(key,0)+1
    m=re.match(r"^0x[0-9A-Fa-f]+\s+(.*)$", ln)
    if not m: continue
    t=m.group(1).strip()
    if not (3 <= len(t) <= 13): continue
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9 /\-\.,:'\(\)%&]*$", t): continue
    rows.append((key,t,ln.split()[0]))
print("每段条数：", dict(sorted(per.items())))
print("短条目候选：", len(rows))
have={}
for k,t,a in rows:
    have.setdefault(t,a)
want=["REC MODE","IMAGE QUALITY","AF MODE","AE METERING","WHITE BALANCE","ISO","SHARPNESS",
      "SATURATION","CONTRAST","HIGHLIGHT","SHADOW","DRIVE MODE","FLASH MODE","METERING","FOCUS",
      "MENU","CANCEL","ENTER","OK","BACK","NEXT","DISPLAY","FORMAT","RESET","LANGUAGE",
      "Brightness","Level","Date","Time","Auto","Manual"]
print("\n关键词命中（大小写不敏感）：")
low={k.lower():v for k,v in have.items()}
for w in want:
    hit=low.get(w.lower())
    print("   %-16s %s" % (w, hit or "-"))
print("\n前 40 条样本：")
for t,a in list(have.items())[:40]:
    print("   %-14s %s" % (t,a))
