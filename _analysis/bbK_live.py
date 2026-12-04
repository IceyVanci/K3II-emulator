
import sys, json
sys.path.insert(0,".")
from k3ii.engine import cpu as CPUmod
IMG=open("_analysis/p0_image.bin","rb").read()
TARGETS={
 0x022EC418:"main:getInstance#1",0x022EC41C:"main:vt[2]load",0x022EC428:"main:vt[2]=consoleInit call",
 0x022EC42C:"main:getInstance#2",0x022EC43C:"main:vt[3]=Initialize call",
 0x022EC440:"main:getInstance#3",0x022EC44C:"main:vt[5]=Start call",
 0x022EC450:"main:after-start",
 0x022ED3D8:"consoleInit",0x022ED700:"Initialize(agg)",0x022ED974:"Start(agg)",
 0x022ED8FC:"startA",0x022ED77C:"startB",0x022ED754:"startC",
 0x022ED66C:"initA",0x022ED46C:"main-init38",0x022ED718:"call-init38",
 0x02714F54:"disp:start-work",0x02714E1C:"disp:task66main",
}
START_METHODS=[0x02308B7C,0x0275B4D8,0x022F7060,0x0271D7DC,0x025140B4,0x025554EC,0x0270DB24,
 0x02736390,0x022F6C94,0x027DA50C,0x0251BCDC,0x0273328C,0x022F6E04,0x02539E54,0x0273CC6C,
 0x02524714,0x02844004,0x02544C80,0x02736250,0x024FB094,0x0254BE34,0x0297C8D8,0x0297C4E0,0x022F522C]
for a in START_METHODS: TARGETS[a]="Start@0x%08X"%a
hits={k:0 for k in TARGETS}
UILO,UIHI=0x02430000,0x02480000
state={"ui":0,"ins_at_first_start":None}
_orig=CPUmod.Cpu._on_code
def patched(self, uc, address, size, user):
    if address in hits:
        hits[address]+=1
        if address==0x022ED974 and state["ins_at_first_start"] is None:
            state["ins_at_first_start"]=self.ins
    elif UILO<=address<UIHI:
        state["ui"]+=1
    _orig(self, uc, address, size, user)
CPUmod.Cpu._on_code=patched
c=CPUmod.Cpu(IMG, mode="strict", with_devices=True)
c.timer_enable=True
r=c.run(max_ins=1_200_000_000)
print("ins=%d stop=%s wfi=%d ticks=%d"%(r["instructions"],r["stop_reason"],r["wfi"],r["timer_ticks"]))
print("UI region hits: %d"%state["ui"])
print("ins at first Start(agg): %s"%state["ins_at_first_start"])
print("")
for a in sorted(TARGETS, key=lambda x:TARGETS[x]):
    print("  %-30s 0x%08X  %d"%(TARGETS[a],a,hits[a]))