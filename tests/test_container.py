from k3ii.firmware import container, verify


def test_decode_fingerprint(package):
    import hashlib
    out = container.decode(package)
    assert len(out) == len(package)
    assert hashlib.sha256(out).hexdigest() == \
        "1b87bf35b290e4b4e8910beb4055c34f97504b65e249ad65e5ccc0402bd14cfc"


def test_checksum_laws(package):
    ok, info = verify.verify(container.decode(package))
    assert ok, info
    assert info["le_sum"] == "0x00000000"
    assert info["be_sum"] == "0x00000000"


def test_header_fields(package):
    _, info = verify.verify(container.decode(package))
    assert info["model"].startswith("PENTAX")
    assert info["primary_iv"].startswith("HOKKTKIYHTNTMU")
    # 型号/脚本 ID 不做具体值断言（实测 0x23A），只保证它们被真的读出来了
    assert int(info["model_id"], 16) != 0
    assert int(info["script_id"], 16) != 0


def test_decode_is_deterministic(package):
    assert container.decode(package) == container.decode(package)


def test_rejects_unknown_size():
    import pytest
    with pytest.raises(ValueError):
        container.decode(b"\x00" * 0x1234)
