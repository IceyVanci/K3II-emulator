import re, struct
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000

# extract printable ASCII runs >=4
runs = []
for m in re.finditer(rb"[\x20-\x7e]{4,}", img):
    runs.append((BASE + m.start(), m.group().decode("ascii")))
print("printable runs(>=4):", len(runs))

KW = ["emmc","mmc","sdio","sd ","nand","flash","extcsd","mbr","fat","partition","sdhc","sd card",
      "scsi","storage","block.reg","readblock","writeblock","cfash","blk"]

files = {"emmc":[], "mmc":[], "sdio":[], "nand":[], "flash":[], "extcsd":[], "mbr":[], "fat":[],
         "partition":[], "sdhc":[], "block.reg":[], "readblock":[], "writeblock":[], "scsi":[], "blk":[]}
for a, s in runs:
    ls = s.lower()
    for k in files:
        if k in ls:
            files[k].append((a, s))

for k in ["emmc","mmc","sdio","nand","extcsd","sdhc","partition","readblock","writeblock","scsi","block.reg"]:
    v = files[k]
    print("\n--- %s : %d runs ---" % (k, len(v)))
    for a, s in v[:40]:
        print("  0x%08X  %s" % (a, s[:130]))
