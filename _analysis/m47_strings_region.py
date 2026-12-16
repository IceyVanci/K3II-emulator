import struct,re
IMG = r'F:\gfx100s-emulator\pentax\_analysis\p0_image.bin'
data=open(IMG,'rb').read(); BASE=0x02000000
a=0x0285F000-0x30; b=0x02860100
chunk=data[a-BASE:b-BASE]
# print printable runs with addresses
i=0
while i < len(chunk):
    j=i
    while j<len(chunk) and 32<=chunk[j]<127: j+=1
    if j-i>=3:
        print('%08X %3d %r' % (a+i, j-i, chunk[i:j].decode('ascii')))
    i=max(j+1,i+1)
