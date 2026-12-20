"""Command line interface.

  perdix generate --seed 42 --config configs/default.yaml --out out/   # full papers
  perdix plot  --kind line --seed 42 --out out/                        # one figure + truth
  perdix table --seed 42 --out out/                                    # one table + truth
  perdix list [--markdown]                                             # generator inventory

Every figure is also written as a Mneme item and registered in the Mneme catalogue
<out>/catalogue.mneme.sqlite (change with --catalogue, switch off with --no-catalogue).
"""

from __future__ import annotations

import argparse
from pathlib import Path

from perdix.config import Config


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="perdix", description="Ground-truth paper generator")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def seeds(p):
        p.add_argument("--seed", type=int, default=1, help="seed of the first item")
        p.add_argument("--n", type=int, default=1, help="number of items (seeds seed .. seed+n-1)")
        p.add_argument("--out", type=Path, default=Path("out"))

    def catalogue(p):
        p.add_argument("--catalogue", type=Path, default=None,
                       help="Mneme catalogue to register the figures in "
                            "(default: <out>/catalogue.mneme.sqlite)")
        p.add_argument("--no-catalogue", action="store_true",
                       help="write the Mneme item files, but register them nowhere")

    g = sub.add_parser("generate", help="generate full paper bundles")
    seeds(g)
    catalogue(g)
    g.add_argument("--config", type=Path, default=None)
    g.add_argument("--no-pdf", action="store_true", help="skip latexmk")
    g.add_argument("--style", default=None,
                   help="figure style for all figures (overrides figure_style in the config)")

    p = sub.add_parser("plot", help="generate single figures with their truth (no paper)")
    seeds(p)
    catalogue(p)
    p.add_argument("--kind", default="line", help="plot kind, see `perdix list`")
    p.add_argument("--style", default="matplotlib",
                   help="figure style: matplotlib, root (real ROOT output, needs PyROOT) or paw "
                        "(real PAW output, needs pawX11 or Docker)")
    p.add_argument("--dpi", type=int, default=150)

    t = sub.add_parser("table", help="generate single tables with their truth (no paper)")
    seeds(t)
    t.add_argument("--kind", default="numeric")
    t.add_argument("--dpi", type=int, default=150)
    t.add_argument("--no-pdf", action="store_true", help="skip the standalone PDF/PNG")

    ls = sub.add_parser("list", help="show the generator inventory")
    ls.add_argument("--markdown", action="store_true")

    args = ap.parse_args(argv)

    if args.cmd == "list":
        from perdix.inventory import as_markdown, as_text
        print(as_markdown() if args.markdown else as_text(), end="" if args.markdown else "\n")
        return 0

    cat = None
    if args.cmd in ("generate", "plot") and not args.no_catalogue:
        from mneme import Catalogue
        path = args.catalogue or args.out / "catalogue.mneme.sqlite"
        path.parent.mkdir(parents=True, exist_ok=True)
        cat = Catalogue(path)
    try:
        for s in range(args.seed, args.seed + args.n):
            if args.cmd == "generate":
                from perdix.generate import generate
                cfg = Config.load(args.config)
                if args.no_pdf:
                    cfg.build_pdf = False
                if args.style:
                    cfg.figure_style = args.style
                print(generate(s, cfg, args.out, cat))
            elif args.cmd == "plot":
                from perdix.items import generate_plot
                print(generate_plot(s, args.kind, args.out, args.style, args.dpi, cat))
            elif args.cmd == "table":
                from perdix.items import generate_table
                print(generate_table(s, args.out, args.kind, args.dpi, build=not args.no_pdf))
    finally:
        if cat is not None:
            cat.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
