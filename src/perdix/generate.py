"""Generate one paper bundle: truth first, then figures/tables, text, LaTeX and PDFs."""

from __future__ import annotations

import json
from pathlib import Path

from perdix import MANIFEST_SCHEMA, __version__
from perdix.config import Config
from perdix.paper.assemble import assemble
from perdix.paper.build import build_pdf
from perdix.plots.line import make_line_plot
from perdix.plots.styles import matplotlib as _mpl_style  # noqa: F401  (registers the style)
from perdix.plots.styles.base import get_style
from perdix.rng import Streams
from perdix.tables.numeric import make_table
from perdix.tables.render_latex import table_to_latex
from perdix.text.blocks import plain
from perdix.text.brief import build_brief
from perdix.text.providers.base import get_provider
from perdix.text.topics import draw_topic
from perdix.truth.manifest import sha256, write_columns_csv, write_json, write_rows_csv

PLOT_MAKERS = {"line": make_line_plot}


def generate(seed: int, config: Config, out_root: Path) -> Path:
    rng = Streams(seed)
    bundle = Path(out_root) / f"paper_{seed:06d}"
    for sub in ("text", "data", "specs", "figures", "latex/tables"):
        (bundle / sub).mkdir(parents=True, exist_ok=True)

    topic = draw_topic(rng.get("topic"))

    # --- figures: data + spec (truth), then rendering by a style
    figures, fig_entries = [], []
    n = 0
    for kind, count in config.figures.items():
        if kind not in PLOT_MAKERS:
            raise NotImplementedError(f"plot kind {kind!r} not implemented yet")
        for _ in range(count):
            n += 1
            fid = f"fig{n:02d}"
            spec, data = PLOT_MAKERS[kind](fid, rng.get(f"{fid}/data"))
            write_columns_csv(bundle / "data" / f"{fid}.csv", data)
            write_json(bundle / "specs" / f"{fid}.json", spec.to_dict())
            style = get_style("matplotlib")
            choices = style.render(spec, data, rng.get(f"{fid}/style"),
                                   bundle / "figures" / fid, config.raster_dpi)
            figures.append((spec, data))
            fig_entries.append({"id": fid, "number": n, "label": f"fig:{fid}", "kind": spec.kind,
                                "style": style.name, "style_choices": choices,
                                "spec": f"specs/{fid}.json", "data": f"data/{fid}.csv",
                                "files": {"vector": f"figures/{fid}.pdf", "raster": f"figures/{fid}.png"}})

    # --- tables
    tables, tab_entries = [], []
    for i in range(1, config.tables + 1):
        tid = f"tab{i:02d}"
        tab = make_table(tid, rng.get(f"{tid}/data"))
        write_rows_csv(bundle / "data" / f"{tid}.csv", [c.header for c in tab.columns], tab.cells)
        write_json(bundle / "specs" / f"{tid}.json", tab.to_dict())
        (bundle / "latex" / "tables" / f"{tid}.tex").write_text(table_to_latex(tab))
        tables.append(tab)
        tab_entries.append({"id": tid, "number": i, "label": f"tab:{tid}",
                            "spec": f"specs/{tid}.json", "data": f"data/{tid}.csv"})

    # --- text from the content brief
    brief = build_brief(topic, figures, tables)
    provider = get_provider(config.text_provider)
    blocks = provider.write(brief, rng.get("text"))
    numbers = {e["id"]: e["number"] for e in fig_entries + tab_entries}
    write_json(bundle / "text" / "brief.json", brief)
    write_json(bundle / "text" / "blocks.json",
               [dict(b.to_dict(), plain=plain(b.text, numbers)) for b in blocks])
    (bundle / "text" / "paper.txt").write_text(_plain_paper(blocks, numbers, fig_entries, tab_entries))
    captions = {b.target: plain(b.text, numbers) for b in blocks if b.role == "caption"}
    for e in fig_entries + tab_entries:
        e["caption"] = captions[e["id"]]

    # --- LaTeX + PDFs
    labels = {e["id"]: e["label"] for e in fig_entries + tab_entries}
    texs = assemble(blocks, [e["id"] for e in fig_entries], [e["id"] for e in tab_entries],
                    labels, bundle / "latex")
    variants = {"vector": {"tex": "latex/main_vector.tex"},
                "raster": {"tex": "latex/main_raster.tex", "dpi": config.raster_dpi}}
    if config.build_pdf:
        for name, tex in texs.items():
            build_pdf(tex, bundle / f"paper_{name}.pdf")
            variants[name]["pdf"] = f"paper_{name}.pdf"

    truth_files = sorted(p for d in ("text", "data", "specs") for p in (bundle / d).iterdir())
    manifest = {
        "schema": MANIFEST_SCHEMA,
        "perdix_version": __version__,
        "seed": seed,
        "config": config.to_dict(),
        "config_hash": config.hash(),
        "topic": topic.to_dict(),
        "text_provider": provider.info(),
        "text": {"blocks": "text/blocks.json", "plain": "text/paper.txt", "brief": "text/brief.json"},
        "variants": variants,
        "figures": fig_entries,
        "tables": tab_entries,
        "checksums": {str(p.relative_to(bundle)): sha256(p) for p in truth_files},
    }
    write_json(bundle / "manifest.json", manifest)
    return bundle


def _plain_paper(blocks, numbers, fig_entries, tab_entries) -> str:
    out, sec = [], 0
    for b in blocks:
        txt = plain(b.text, numbers)
        if b.role == "section":
            sec += 1
            out.append(f"{sec} {txt}")
        elif b.role == "caption":
            prefix = "Figure" if b.target.startswith("fig") else "Table"
            out.append(f"{prefix} {numbers[b.target]}: {txt}")
        elif b.role == "abstract":
            out.append(f"Abstract\n{txt}")
        else:
            out.append(txt)
    return "\n\n".join(out) + "\n"


def load_brief(bundle: Path) -> dict:
    return json.loads((bundle / "text" / "brief.json").read_text())
