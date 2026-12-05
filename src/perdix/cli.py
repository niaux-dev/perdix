"""Command line interface: perdix generate --seed 42 --config configs/default.yaml --out out/"""

from __future__ import annotations

import argparse
from pathlib import Path

from perdix.config import Config


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="perdix", description="Ground-truth paper generator")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate", help="generate paper bundles")
    g.add_argument("--seed", type=int, default=1, help="master seed of the first paper")
    g.add_argument("--n", type=int, default=1, help="number of papers (seeds seed .. seed+n-1)")
    g.add_argument("--config", type=Path, default=None)
    g.add_argument("--out", type=Path, default=Path("out"))
    g.add_argument("--no-pdf", action="store_true", help="skip latexmk")
    args = ap.parse_args(argv)

    if args.cmd == "generate":
        from perdix.generate import generate
        cfg = Config.load(args.config)
        if args.no_pdf:
            cfg.build_pdf = False
        for s in range(args.seed, args.seed + args.n):
            print(generate(s, cfg, args.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
