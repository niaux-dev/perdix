# Perdix

[![tests](https://github.com/niaux-dev/perdix/actions/workflows/tests.yml/badge.svg)](https://github.com/niaux-dev/perdix/actions/workflows/tests.yml)
[![gallery](https://img.shields.io/badge/gallery-niaux--dev.github.io%2Fperdix-F57816)](https://niaux-dev.github.io/perdix/)

Perdix is Daedalus's nephew and apprentice, and the most inventive figure in the myth. 
He's credited with inventing the saw, which he modelled on a fish's spine, and the compass for drawing circles. 
He took ideas from nature and turned them into new tools. 

That suits a generator.

## Status

Milestone 1 of [PLAN.md](PLAN.md): one paper per seed with template text, a line plot and a
numeric table, saved truth, and a LaTeX paper built twice (vector and rasterised figures).

## Quick start

Needs Python 3.10+, and a TeX distribution with `latexmk` for the PDFs.

```bash
pip install -e ".[dev]"
perdix generate --seed 42 --config configs/default.yaml --out out/
perdix generate --seed 1 --n 100 --out out/     # a corpus, seeds 1..100
perdix generate --seed 42 --no-pdf               # truth + LaTeX only
perdix plot --kind line --seed 42 --out out/      # one figure + truth, no paper
perdix table --seed 42 --out out/                 # one table + truth (cropped PDF/PNG)
perdix list                                       # what generators exist
pytest
```

Single figures and tables (`perdix plot`, `perdix table`) use the same code as the paper
pipeline, so they are the building blocks for plot-only and table-only extractors. Each writes
`plot_<kind>_<seed>/` or `table_<kind>_<seed>/` with the data, spec, rendered files and a
`truth.json`. The same seed gives the same item as figure 1 / table 1 of that seed's paper.
A paper can also leave out figures (`figures: {}`) or tables (`tables: 0`) in the config.

The list of available and planned generators is in [docs/generators.md](docs/generators.md)
(regenerate with `perdix list --markdown > docs/generators.md`; a test fails if it is stale).

### Gallery

The [generator gallery](https://niaux-dev.github.io/perdix/) shows every generator kind, by
category (plots now, tables and more later), with five examples each. The examples are the
bundles the kind's CI test checked: every generator has a `tests/test_plot_<kind>.py` or
`tests/test_table_<kind>.py` (a test enforces this), and with `PERDIX_GALLERY_DIR` set,
`tests/kind_checks.py` copies the first five checked bundles into `<dir>/<category>/<kind>/`.
CI fails if any registered kind exported fewer than five (`build_gallery.py --strict`),
uploads them as the `gallery` artifact, and on every push to main the `pages` job builds
the site and deploys it. Tables need `latexmk` and `pdftoppm` for their PNGs.

Each plot example is a [Polyidus](https://github.com/niaux-dev/polyidus) flip card: the figure on
the front, and behind the small Polyidus icon the figure's Mneme record (id, stage, producer,
sources, sign-offs, access, links, change log) with downloads. Polyidus is only a gallery
dependency (`pip install -e ".[gallery]"`, included in `dev`); the generator does not use it.
Locally:

```bash
PERDIX_GALLERY_DIR=$PWD/gallery pytest -q
python tools/build_gallery.py --strict --gallery gallery/ --out _site/   # open _site/index.html
```

Each paper lands in `out/paper_<seed>/`:

| Path | Content |
|---|---|
| `manifest.json` | entry point: seed, config, topic, figures, tables, variants, checksums |
| `text/blocks.json`, `text/paper.txt`, `text/brief.json` | text truth (blocks with roles), plain text, the brief the text was written from |
| `data/figNN.csv`, `specs/figNN.json` | exact plotted data and the plot spec |
| `data/tabNN.csv`, `specs/tabNN.json` | table cells as printed, plus raw values |
| `mneme/figNN.mneme.json` or `.parquet` | the figure as a Mneme item (see below) |
| `figures/figNN.pdf`, `.png` | rendered figures (`root` style: also `.svg` and `.root`; `paw` style: also `.eps` and `.kumac`) |
| `latex/` | `main_vector.tex`, `main_raster.tex`, table sources |
| `paper_vector.pdf`, `paper_raster.pdf` | the two paper variants |

### Figure styles: matplotlib, real ROOT and real PAW

Figures are drawn by a pluggable figure style; the truth (data, spec, Mneme item) does not
depend on it. `matplotlib` is the default. `root` draws every plot kind with real ROOT through
PyROOT (TGraph, TGraphErrors, TH1D, THStack, TH2D, TPie, TGaxis, divided canvases, ...) and
saves what ROOT itself writes: PDF, SVG, PNG and a `.root` file with the canvas and the drawn
objects. It needs PyROOT (`pip install 'perdix[root]'`, ROOT's PyPI wheel, Python >= 3.11; a
conda-forge `root` works as well):

```bash
perdix plot --kind hist1d --style root --seed 1 --out out/
perdix generate --style root --seed 1 --out out/        # or figure_style: root in the config
```

ROOT's own output is kept, with three changes for reproducible files: the PDF page is the
canvas (ROOT prints on an A4 sheet, the canvas in ROOT's CropBox), the PDF/SVG creation dates
are fixed and the `.root` file is written with ROOT's `reproducible` option. The same seed
gives the same bytes.

`paw` draws with real PAW, CERNLIB's Physics Analysis Workstation (all 15 kinds). Perdix writes a KUMAC macro the way a PAW user would type it (data inline,
HISTOGRAM/PLOT, NULL + GRAPH, HPLOT/ERRORS, ATITLE, a hand-drawn key), runs
`pawX11 -w 1 -b` on it, and keeps what PAW (HIGZ) writes: Encapsulated PostScript, turned into
PDF and PNG by Ghostscript, plus the macro. The style varies what PAW figures look like: HIGZ
software fonts (text drawn as stroked lines, no glyphs) or PostScript fonts, black and white
with hatching or colour, the statistics box, the histogram title under the x axis, the
picture box and a date stamp. Labels are written as in PAW: `(GeV)` for `[GeV]`, `?bias!` for
a subscript. PAW keeps numbers in single precision, so drawn values are the truth in float32.

PAW comes from `pawX11` on PATH (e.g. Debian's `paw` package), or else from Docker/Podman
with Jefferson Lab's unmodified CERNLIB image, pinned by digest: `jeffersonlab/cernlib:2026`
on arm64 (Apple Silicon, native) and `:2023` on amd64. Each figure is a `docker exec` into a
running container (well under a second). PAW needs an X display even in batch mode (hatched
fills and PostScript fonts crash without one): on a Linux host with `Xvfb` Perdix starts it
there (with X bitmap fonts installed, e.g. Debian's `xfonts-75dpi`: PAW asks the X server for
fonts and reports an error without them), mounts its socket and runs one container per process; otherwise (macOS) it installs
Xvfb, X bitmap fonts and Ghostscript in the container with dnf (about a minute) and keeps
that container (`perdix-paw-<hash>`) running for later calls; `docker rm -f` it when done. Ghostscript
on the host is used when `gs` is on PATH. Macros run in `~/.cache/perdix/paw`
(`PERDIX_PAW_WORK`), which is mounted into the container.

```bash
perdix plot --kind hist1d --style paw --seed 1 --out out/
PERDIX_PAW_TESTS=1 pytest tests/test_style_paw.py      # the PAW tests (skipped otherwise)
```

### Mneme items and catalogue

Every figure is also written in [Mneme](https://github.com/niaux-dev/mneme), the Daedalus
common data model, as `mneme/figNN.mneme.json` (Parquet above 1000 table cells): a description
of what is drawn, one long data table, and the record (stage `generated`, producer `perdix`,
source = the generator run with its seed, bundle and figure, confidentiality `open`, and
`rendered_as` links to the PDF and PNG). The item id is the Mneme content hash; it does not
depend on the figure style, and figure 1 of paper 42 has the same id as `perdix plot --seed 42`.
`manifest.json` / `truth.json` give each figure's `mneme.id` and `mneme.file`.

`perdix generate` and `perdix plot` register the items in the catalogue
`<out>/catalogue.mneme.sqlite` (`--catalogue PATH` to use another, `--no-catalogue` for none):

```bash
mneme catalogue search out/catalogue.mneme.sqlite --kind hist1d --stage generated
```

The same numbers made twice keep one record: a rerun reuses the catalogue's record and adds the
new file location. `SOURCE_DATE_EPOCH` fixes the record's creation time for byte-identical files.
Tables are not Mneme items yet (Mneme v1 has plots only).

## Adding a plot kind

1. `src/perdix/plots/kinds/<kind>.py`: a generator `make(fig_id, rng) -> (PlotSpec, data)` and a
   `facts(spec, data)` function (what the text may say, with the quoted numbers), registered
   with `@register_plot(...)`. Modules in that folder are loaded automatically.
2. `src/perdix/plots/styles/matplotlib/kinds/<kind>.py` and `src/perdix/plots/styles/root/kinds/<kind>.py`:
   the drawers, registered with `@drawer("<kind>")` (`tests/test_style_root.py` checks every
   kind with ROOT) and `src/perdix/plots/styles/paw/kinds/<kind>.py` (with PAW); a kind
   that one of them cannot draw lists its styles in `register_plot(..., styles=...)`.
3. A converter to Mneme (description + long table) in `CONVERTERS` in `src/perdix/truth/to_mneme.py`.
4. `tests/test_plot_<kind>.py`: call `check_plot_kind("<kind>", tmp_path)` (saved data is exact,
   files are valid, same seed gives the same bytes, works inside a paper) plus checks for the kind.
5. Remove the kind from `PLANNED_PLOTS` in `src/perdix/inventory.py` and run
   `perdix list --markdown > docs/generators.md`.

CI (`.github/workflows/tests.yml`) runs the tests on Python 3.10-3.13, once more with
LaTeX installed so the PDF tests run too, and once with PyROOT for the `root` style and once with PAW (Docker) for the `paw` style; it uploads a small sample corpus as an artifact.
