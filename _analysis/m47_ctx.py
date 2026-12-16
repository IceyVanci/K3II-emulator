import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
d=open(r'F:\gfx100s-emulator\pentax\_analysis\p0_image.bin','rb').read(); B=0x02000000
for a in [int(x,16) for x in sys.argv[1:]]:
    print('====',hex(a)); print(d[a-B:a-B+400].decode('latin1').replace(chr(0),'|'))
