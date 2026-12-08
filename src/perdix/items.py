"""Building single figures and tables, on their own or as part of a paper.

`build_figure` / `build_table` write the truth (data + spec) and the rendered output into a
bundle directory and return the manifest entry. The paper pipeline (perdix.generate) calls
them for every figure and table; `generate_plot` / `generate_table` call them for one item
and write a small truth.json, so plot or table extractors can be developed on their own.

Every figure is also written as a Mneme item (bundle/mneme/<id>.mneme.json or .parquet, stage
"generated", see perdix.truth.to_mneme) and, if a catalogue is given, registered in it.

Random streams are named by item id ("fig01/data", "fig01/style", "tab01/data"), so
`perdix plot --seed 42` gives the same figure as fig01 of paper 42 (same kind and style).
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from perdix import __version__
from perdix.paper.build import build_pdf
from perdix.plots.registry import get_plot_generator
from perdix.plots.styles import matplotlib as _mpl_style  # noqa: F401  (registers the style)
from perdix.plots.styles.base import get_style
from perdix.rng import Streams
from perdix.tables.registry import get_table_generator
from perdix.tables.render_latex import table_to_latex
from perdix.truth.manifest import sha256, to_jsonable, write_columns_csv, write_json, write_rows_csv
from perdix.truth.to_mneme import open_catalogue, plot_item, write_item

PLOT_SCHEMA = "perdix/plot/1"
TABLE_SCHEMA = "perdix/table/1"


def build_figure(bundle: Path, fid: str, number: int, kind: str, streams: Streams,
                 style_name: str = "matplotlib", dpi: int = 150, catalogue=None):
    """Data + spec (truth), rendering, then the Mneme item. Returns (spec, data, manifest entry).

    catalogue: an open mneme.Catalogue to register the item in, or None.
    """
    for sub in ("data", "specs", "figures"):
        (bundle / sub).mkdir(parents=True, exist_ok=True)
    gen = get_plot_generator(kind)
    if style_name not in gen.styles:
        raise ValueError(f"style {style_name!r} cannot draw {kind!r} (supports {gen.styles})")
    spec, data = gen.make(fid, streams.get(f"{fid}/data"))
    data_file = f"data/{fid}.{gen.file_format}"
    if gen.file_format == "csv":
        write_columns_csv(bundle / data_file, data)
    else:
        write_json(bundle / data_file, to_jsonable(data))
    write_json(bundle / "specs" / f"{fid}.json", spec.to_dict())
    style = get_style(style_name)
    choices = style.render(spec, data, streams.get(f"{fid}/style"), bundle / "figures" / fid, dpi)
    entry = {"id": fid, "number": number, "label": f"fig:{fid}", "kind": spec.kind,
             "style": style.name, "style_choices": choices,
             "spec": f"specs/{fid}.json", "data": data_file,
             "files": {"vector": f"figures/{fid}.pdf", "raster": f"figures/{fid}.png",
                       **{k: f"figures/{fid}.{ext}" for k, ext in style.extra_files.items()}}}
    item = plot_item(spec, data, seed=streams.seed, bundle=bundle.name, figure=fid, number=number,
                     rendered=list(entry["files"].values()))
    item, rel = write_item(item, bundle, fid, catalogue)
    entry["mneme"] = {"id": item.id, "file": rel}
    return spec, data, entry


def build_table(bundle: Path, tid: str, number: int, streams: Streams, kind: str = "numeric"):
    """Table values + spec (truth) and its LaTeX source. Returns (spec, manifest entry)."""
    for sub in ("data", "specs", "latex/tables"):
        (bundle / sub).mkdir(parents=True, exist_ok=True)
    tab = get_table_generator(kind).make(tid, streams.get(f"{tid}/data"))
    write_rows_csv(bundle / "data" / f"{tid}.csv", [c.header for c in tab.columns], tab.cells)
    write_json(bundle / "specs" / f"{tid}.json", tab.to_dict())
    (bundle / "latex" / "tables" / f"{tid}.tex").write_text(table_to_latex(tab))
    entry = {"id": tid, "number": number, "label": f"tab:{tid}", "kind": kind,
             "spec": f"specs/{tid}.json", "data": f"data/{tid}.csv",
             "latex": f"latex/tables/{tid}.tex"}
    return tab, entry


def _checksums(bundle: Path) -> dict:
    # Not mneme/: a Mneme item file carries its record (creation time, later sign-offs), so
    # its bytes change by design; the item id is its content hash.
    files = sorted(p for d in ("data", "specs") for p in (bundle / d).iterdir())
    return {str(p.relative_to(bundle)): sha256(p) for p in files}


def generate_plot(seed: int, kind: str, out_root: Path, style: str = "matplotlib", dpi: int = 150,
                  catalogue=None) -> Path:
    """One figure on its own: data, spec, Mneme item, PDF + PNG and truth.json.

    catalogue: a mneme.Catalogue or the path of one (created if missing), or None.
    """
    bundle = Path(out_root) / f"plot_{kind}_{seed:06d}"
    cat, opened = open_catalogue(catalogue)
    try:
        _, _, entry = build_figure(bundle, "fig01", 1, kind, Streams(seed), style, dpi, cat)
    finally:
        if opened:
            cat.close()
    write_json(bundle / "truth.json", {
        "schema": PLOT_SCHEMA, "perdix_version": __version__, "seed": seed, "dpi": dpi,
        "figure": entry, "checksums": _checksums(bundle)})
    return bundle


_STANDALONE = r"""\documentclass[border=4pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}
\usepackage{booktabs}
\pdftrailerid{}
\begin{document}
\input{tables/%s.tex}
\end{document}
"""


def generate_table(seed: int, out_root: Path, kind: str = "numeric", dpi: int = 150,
                   build: bool = True) -> Path:
    """One table on its own: values, spec, LaTeX, and (if build) a cropped PDF + PNG."""
    bundle = Path(out_root) / f"table_{kind}_{seed:06d}"
    _, entry = build_table(bundle, "tab01", 1, Streams(seed), kind)
    files = {"latex": entry["latex"]}
    if build:
        tex = bundle / "latex" / "table_tab01.tex"
        tex.write_text(_STANDALONE % "tab01")
        build_pdf(tex, bundle / "tab01.pdf")
        files["vector"] = "tab01.pdf"
        if shutil.which("pdftoppm"):
            subprocess.run(["pdftoppm", "-r", str(dpi), "-png", "-singlefile", "tab01.pdf", "tab01"],
                           cwd=bundle, check=True)
            files["raster"] = "tab01.png"
    entry["files"] = files
    write_json(bundle / "truth.json", {
        "schema": TABLE_SCHEMA, "perdix_version": __version__, "seed": seed, "dpi": dpi,
        "table": entry, "checksums": _checksums(bundle)})
    return bundle
