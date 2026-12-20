"""镜像校验：两条校验律 + 头部字段。

校验律（本轮实测复核）：
  主镜像区 [0, 副头基址) 的 32 位**小端**字和 = 0
  副镜像区 [副头基址, 末尾) 的 32 位**大端**字和 = 0
这两条是本项目唯一的「免费 oracle」：解码或重打包实现错了，它们立刻不为 0。
"""

from .container import SECONDARY


def le_word_sum(data: bytes, start: int, end: int) -> int:
    total = 0
    for off in range(start, end - 3, 4):
        total = (total + int.from_bytes(data[off:off + 4], "little")) & 0xFFFFFFFF
    return total


def be_word_sum(data: bytes, start: int, end: int) -> int:
    total = 0
    for off in range(start, end - 3, 4):
        total = (total + int.from_bytes(data[off:off + 4], "big")) & 0xFFFFFFFF
    return total


def header_fields(data: bytes) -> dict:
    secondary = SECONDARY.get(len(data), 0x1000000)

    def text(off, n):
        raw = data[off:off + n].split(b"\x00", 1)[0]
        return raw.decode("latin1", "replace").rstrip()

    return {
        "primary_iv": text(0x100, 16),
        "copyright": text(0x124, 42),
        "model": text(0x14E, 14),
        "version": text(0x15C, 20),
        "model_id": "0x%X" % int.from_bytes(data[0x110:0x114], "little"),
        "script_id": "0x%X" % int.from_bytes(data[0x114:0x118], "little"),
        "compensation_word": "0x%08X" % int.from_bytes(data[0x1F0:0x1F4], "little"),
        "secondary_iv": text(secondary, 16),
        "secondary_model": text(secondary + 0x40, 16),
    }


def verify(data: bytes):
    secondary = SECONDARY.get(len(data))
    if secondary is None:
        return False, {"error": "unsupported size 0x%X" % len(data)}
    le = le_word_sum(data, 0, secondary)
    be = be_word_sum(data, secondary, len(data))
    fields = header_fields(data)
    ok = (le == 0 and be == 0
          and fields["primary_iv"].startswith("HOKKTKIYHTNTMU")
          and fields["model"].startswith("PENTAX"))
    return ok, {"le_sum": "0x%08X" % le, "be_sum": "0x%08X" % be, **fields}
