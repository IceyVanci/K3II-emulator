import re, sys, struct
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
print("len=%d (0x%X)" % (len(img), len(img)))

KW = ["emmc","mmc","sdio","sdhc","sdcard","sd_card","nand","flash","extcsd","ext_csd","csd","cid",
      "mbr","fat","partition","sector","block","blk","scsi","usb_ms","xfer","dma","crc",
      "BLOCK.REG","CFlash","CEmmc","CSd","CNand","CSdio","storage","Storage","STORAGE",
      "ReadBlock","WriteBlock","read_block","write_block","erase","Erase","trim","Trim",
      "mount","Mount","filesystem","FileSystem","inode","cluster","boot sector","BPB"]

low = img.lower()
print("\n=== 1) byte-level substring counts (case-insensitive over whole image) ===")
for k in ["emmc","mmc","sdio","nand","flash","extcsd","mbr","fat16","fat32","fat","partition","sdhc","sdcard","scsi","storage",
          "cfashmemory","cflashmemorydriver","readblock","writeblock"]:
    print("  %-18s %6d" % (k, low.count(k.encode())))
