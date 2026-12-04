
import re
IMG=open(r"_analysis/p0_image.bin","rb").read()
BASE=0x02000000
WORDS=["WHITE","BALANCE","QUALITY","DRIVE","FLASH","METERING","SENSITIVITY","BRACKETING",
       "DISTORTION","ABERRATION","DUST","HIGHLIGHT","SHADOW","CLARITY","SKIN","TONE",
       "Copyright","Corners","AUTO","MODE","Mode","MENU","Cancel","DELETE","FORMAT","RESET"]
for w in WORDS:
    n=IMG.count(w.encode())
    print("%-14s %5d"%(w,n))
print("")
# UTF-16LE check for MENU / WHITE BALANCE
for w in ["MENU","WHITE BALANCE","IMAGE QUALITY","MODE"]:
    n16=IMG.count(w.encode("utf-16-le"))
    print("utf16le %-14s %5d"%(w,n16))
print("")
# resource-ish structure probe: look for a table of (u16 id,u16 len) followed by text
print("total printable ascii strings len>=8: %d"%len(re.findall(rb"[ -~]{8,}",IMG)))
