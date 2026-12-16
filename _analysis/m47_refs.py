import struct, sys
IMG = r'F:\gfx100s-emulator\pentax\_analysis\p0_image.bin'
data = open(IMG,'rb').read(); BASE=0x02000000
def find(v):
    b = struct.pack('<I', v)
    out=[]; i=data.find(b)
    while i!=-1:
        out.append(BASE+i); i=data.find(b,i+1)
    return out
if __name__=='__main__':
    for a in sys.argv[1:]:
        v=int(a,16); hits=find(v)
        print('%08X: %d hits' % (v,len(hits)), ' '.join('%08X'%h for h in hits[:200]))
