import struct, sys
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img) & ~3
TARGETS = {
    0x0261604C: "report_notify",
    0x022EC348: "dsp_dispatch",
    0x022F1E3C: "build_record",
    0x0273D09C: "print_undef",
    0x0273D0BC: "print_prefetch",
    0x0273D0DC: "print_dataabort",
    0x0273D024: "dsp_ack",
    0x02753C3C: "dsp_status_get",
    0x022EC3A4: "dsp_init_cb",
}
hits = {t: [] for t in TARGETS}
for off in range(0, N, 4):
    w = struct.unpack_from("<I", img, off)[0]
    if (w & 0x0F000000) != 0x0B000000:   # BL (cond=1110, 1011)
        continue
    imm = w & 0x00FFFFFF
    if imm & 0x00800000: imm -= 0x01000000
    site = BASE + off
    tgt = (site + 8 + imm * 4) & 0xFFFFFFFF
    if tgt in hits:
        hits[tgt].append(site)
for t, name in TARGETS.items():
    h = hits[t]
    print("%-16s 0x%08X  callers=%d  %s" % (name, t, len(h), " ".join("0x%08X" % x for x in h[:16])))
