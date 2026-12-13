
import hashlib, json, pathlib, struct, subprocess, sys
ROOT = pathlib.Path(r"F:\gfx100s-emulator\pentax")
BIN = ROOT / "_analysis" / "atlas" / "glyphs.bin"
def header_of(path):
    data = path.read_bytes()
    magic = data[:8]
    ver, hlen = struct.unpack_from("<II", data, 8)
    hdr = json.loads(data[16:16+hlen].decode("utf-8"))
    return magic, ver, hdr, data[16+hlen:]
rows = []
for i in range(2):
    subprocess.run([sys.executable, "-u", str(ROOT/"_analysis/atlas/atlas_build.py")],
                   cwd=str(ROOT), capture_output=True)
    magic, ver, hdr, payload = header_of(BIN)
    rows.append((hashlib.sha256(payload).hexdigest()[:16], hdr.get("payload_sha256", "")[:16],
                 hdr.get("entries"), hashlib.sha256(BIN.read_bytes()).hexdigest()[:16],
                 hdr.get("meta", {}).get("built_at")))
for r in rows:
    print("payload_sha16=%s header_payload16=%s entries=%s file_sha16=%s built_at=%r" % r)
print("payload 两次相同:", rows[0][0] == rows[1][0])
print("整文件两次相同:", rows[0][3] == rows[1][3])
