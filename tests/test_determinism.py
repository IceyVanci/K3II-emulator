"""确定性：同一镜像 + 同一参数必须逐字节一致。

这条不是洁癖。P0 验收就是靠它：日记里一旦混进时间戳或哈希序，就没法判断
「这次和上次的差异」到底来自模型改动还是来自随机。
"""

import hashlib

from k3ii.engine.cpu import Cpu


def _journal_bytes(image, max_ins=120_000) -> bytes:
    cpu = Cpu(image, mode="strict", with_devices=True)
    cpu.run(max_ins=max_ins)
    out = []
    for r in cpu.journal.records:
        out.append("%d|%d|%08X|%s|%08X|%d|%08X|%s|%s"
                   % (r.seq, r.ins, r.pc, r.kind, r.addr, r.size, r.value,
                      r.region, r.reason))
    return ("\n".join(out)).encode()


def test_journal_is_byte_identical(image):
    a = _journal_bytes(image)
    b = _journal_bytes(image)
    assert a == b
    assert hashlib.sha256(a).hexdigest() == hashlib.sha256(b).hexdigest()


def test_instruction_count_is_identical(image):
    c1 = Cpu(image, mode="strict", with_devices=True)
    s1 = c1.run(max_ins=120_000)
    c2 = Cpu(image, mode="strict", with_devices=True)
    s2 = c2.run(max_ins=120_000)
    assert s1["instructions"] == s2["instructions"]
    assert s1["device_writes"] == s2["device_writes"]
    assert s1["exceptions"] == s2["exceptions"]


def test_boot_mirror_matches_image_head(image):
    cpu = Cpu(image, mode="strict", with_devices=True)
    head = bytes(cpu.mu.mem_read(0, 0x40))
    assert head == image[:0x40]
