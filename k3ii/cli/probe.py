"""probe decode / probe verify"""

import argparse
import hashlib
import json
import sys

from ..firmware import container, verify as fx


def cmd_decode(args) -> int:
    data = open(args.pkg, "rb").read()
    image = container.decode(data)
    open(args.out, "wb").write(image)
    digest = hashlib.sha256(image).hexdigest()
    print(json.dumps({"in": args.pkg, "out": args.out, "size": len(image),
                      "sha256": digest}, indent=2))
    return 0


def cmd_verify(args) -> int:
    data = open(args.image, "rb").read()
    ok, info = fx.verify(data)
    print(json.dumps({"ok": ok, **info}, indent=2))
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="probe")
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("decode", help="官方包 -> 平坦镜像")
    d.add_argument("pkg")
    d.add_argument("--out", required=True)
    d.set_defaults(func=cmd_decode)

    v = sub.add_parser("verify", help="两条校验律 + 头部字段")
    v.add_argument("image")
    v.set_defaults(func=cmd_verify)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
