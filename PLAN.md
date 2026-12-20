# Perdix — plan for a ground-truth paper generator

Status: draft for review (2026-12-04). No code yet.

## 1. Purpose

Perdix generates fake but realistic "papers" whose every element is known exactly,
so that Lynceus (extraction of text, plots, tables) can be developed and scored against truth.

One generation run = one **paper bundle**:

```
truth (text + data + specs)  ->  rendered assets (plots, tables)  ->  LaTeX paper  ->  PDF (vector) + PDF (raster)
```

Everything is reproducible from a single integer seed plus a config file.

## 2. Repository layout

```
perdix/
  pyproject.toml            # package "perdix", CLI entry point "perdix"
  README.md
  PLAN.md
  src/perdix/
    cli.py                  # perdix generate --seed 42 --config configs/default.yaml --out out/
    config.py               # pydantic models for the config + manifest schema
    rng.py                  # seed handling: one master seed -> named child streams
    text/
      topics.py             # topic vocabulary (detector/physics flavoured)
      brief.py              # content brief: topic + figure/table facts the text must use
      providers/
        base.py             # TextProvider interface
        template.py         # offline template grammar (tests, CI, no LLM)
        acp.py              # default: drive a local coding agent over ACP
        api.py              # direct API call (CI, batch runs)
        mcp_sampling.py     # optional: ask the calling agent's model via MCP sampling
      cache.py              # stores prompts + responses so papers can be rebuilt exactly
    data/
      functions.py          # line/curve families (poly, exp, gauss, power law, ...)
      samplers.py           # 1D/2D distributions, categories for pie/bar, noise models
      tables.py             # random numeric tables (units, precision, uncertainties)
    plots/
      spec.py               # PlotSpec: what the plot shows, independent of any style
      styles/
        base.py             # FigureStyle interface: render(spec, data) -> PDF + PNG
        matplotlib/         # first style; one module per plot type
        root/               # real ROOT via PyROOT (optional extra perdix[root])
        paw/                # real PAW (CERNLIB) via KUMAC macros; runner.py runs PAW
        office/             # later: Excel/PowerPoint-like charts
    tables/
      render_latex.py       # table spec + data -> booktabs LaTeX
    paper/
      templates/            # Jinja2 LaTeX templates (article, two-column, ...)
      assemble.py           # builds main.tex for vector and raster variants
      build.py              # runs latexmk, collects PDFs
    mcp/
      server.py             # Perdix as an MCP server (tools: generate_paper, get_truth, score)
    truth/
      manifest.py           # writes/reads manifest.json, schema version
    score/
      text.py, plots.py, tables.py, report.py   # compare Lynceus output against truth
  configs/
    default.yaml            # what to generate and in which proportions
  tests/                    # determinism (same seed -> same bytes), schema, round trips
  examples/                 # a small committed sample bundle for quick checks
```

## 3. Generators

### 3.1 Topics and text (LLM-generated)
Decision (Andi, 2026-12-04): the text is written by an LLM, and the design should let it be
driven by a local coding agent. ACP here means the Agent Client Protocol (decided 2026-12-04).

- **Order**: data, figures and tables are generated first. Then a **content brief** is built:
  the topic (drawn from HEP/detector vocabulary), the paper outline, and for each figure/table
  its kind, axis quantities and a few key numbers ("resolution improves from 12.3 µm to 8.1 µm").
  The LLM writes title, abstract, sections and captions from that brief, so text and data agree.
- **TextProvider interface**: `write(brief, block_role) -> text`. Implementations:
  - `template`: offline grammar, deterministic; used for unit tests and CI.
  - `acp` (**default**): Perdix acts as an ACP *client*. It starts the local coding agent
    you configure (e.g. Claude Code through its ACP adapter, Gemini CLI, or any other
    ACP-capable agent) over stdio, opens a session, sends the content brief as a prompt and
    reads back the text. It uses whatever model and subscription the agent already has, so
    Perdix needs no API key. The agent is asked for text only; Perdix does not grant it file
    or terminal access.
  - `api`: Perdix calls a model API directly with a key. Simplest for CI and large batches.
  - `mcp_sampling` (optional): when an agent calls Perdix through its MCP server, Perdix can
    ask that agent's model to write the text (MCP "sampling"). Client support for sampling
    is uneven, so this is not the default.
- **Perdix as an MCP server** (`perdix mcp`): tools `generate_paper(seed, config)`,
  `get_truth(paper_id)`, `score(paper_id, prediction)`. An agent can then build a corpus and
  score Lynceus without touching the CLI.
- **Why both protocols**: they point in opposite directions. ACP is for Perdix to *use* an
  agent (Perdix calls the agent for text). MCP is for an agent to *use* Perdix (the agent
  calls Perdix to make papers, fetch truth and score). The core stays protocol-free; each
  protocol is a thin adapter.
- **Reproducibility**: LLM output is not deterministic, so every prompt, provider, model id
  and response is stored in the bundle (`text/llm_log.jsonl`) and in a cache keyed by
  seed + prompt hash. Rebuilding a paper reuses the cached text exactly.
- **Checks**: after generation, verify that the numbers quoted in the text match the brief;
  reject and retry (or flag in the manifest) when the LLM invents values.
- **Truth saved**: every block as plain text with its role (`title`, `abstract`, `section`,
  `paragraph`, `caption`) and its order, plus a LaTeX-free plain-text version of the paper.

### 3.2 Data → plots
Plot types (first iteration):

| Type | Data saved | Notes |
|---|---|---|
| line | x, y per series | 1–5 series, optional log axes |
| markers / dots | x, y, optional y-errors | error bars are an important extraction case |
| scatter | x, y (N points) | N from 20 to a few thousand |
| hist 1D | bin edges, counts, optional raw sample | filled / step styles |
| hist stacked | bin edges, counts per component | 2–6 components, legend required |
| hist 2D | x/y edges, 2D counts | colour map + colour bar |
| pie | labels, values | 3–8 slices, with/without percentages |

- Each plot is described by a **PlotSpec** (type, title, axis labels + units, ranges, linear/log,
  legend entries, figure size). Spec fields are drawn randomly within sane bounds; the spec is
  saved as truth. The spec says *what* is shown, not how it looks.
- **Pluggable figure styles** (decision, 2026-12-04): a `FigureStyle` turns spec + data into a
  vector file and a PNG. The style and its own random choices (colours, markers, fonts, tick
  density, grid) are recorded in the manifest, so scoring can be split by style.
  1. `matplotlib` — first, default.
  2. `root` — figures drawn by real ROOT through PyROOT (TGraph, TH1D, THStack, TH2D, TPie,
     ...), saved by ROOT as PDF, SVG, PNG and a .root file (decision 2026-12-08, replaces the
     mplhep look of 2026-12-04: real ROOT output makes the extraction tests realistic).
  3. `paw` — figures drawn by real PAW (CERNLIB) from a KUMAC macro, as old (1990s-2000s) HEP
     papers have them (decision 2026-12-20, Andi). See section 3.2b.
  4. `office` — Excel/PowerPoint-like charts. Start by imitating the look in matplotlib; later
     possibly real charts via openpyxl/python-pptx rendered with LibreOffice headless.
  A paper can mix styles, which is what real papers with copied-in figures look like.
- Data stored as the exact values that were drawn (no re-binning after the fact).

### 3.2b The `paw` style (added 2026-12-20)

PAW figures are what many older HEP papers contain, and they are hard for extractors: the
default HIGZ software font draws text as stroked lines (no glyphs), hatched fills are hundreds
of loose line segments, units are in round brackets, and the statistics box, the histogram
title under the x axis and `ZONE` panels are typical.

- How it runs: a KUMAC macro per figure, `pawX11 -w 1 -b`, HIGZ EPS (metafile -113) ->
  Ghostscript PDF and PNG. PAW from `pawX11` on PATH or the unmodified jeffersonlab/cernlib
  image (2026 tag arm64, 2023 tag amd64, pinned by digest), one container per process.
  PAW needs an X server even in batch mode (`-w 0` segfaults on hatching): host Xvfb on
  Linux, Xvfb installed in the container elsewhere.
- Truth is unchanged (style-independent); PAW draws in float32. The macro is kept as
  `figNN.kumac` with the data inline, the EPS as `figNN.eps`.
- PRs: **P1** runner, macro writer, hist1d / line / markers, CI job `paw` (done in the first
  PR). **P2** scatter, hist_stacked (hatched and filled), bar, band, profile, ratio (done in the second PR: stacked = HISTOGRAM/OPERATIONS/ADD, hatching on a white underlay; horizontal bars as FA boxes since HPLOT has no HBAR; ratio = two frames via ZONE 1 1 1 S). **P3**
  hist2d, contour, matrix, multipanel, twin_y, pie (done in the third PR: hist2d as 2DHISTO
  BOX/COL/COLZ, or fill-area cells where HBOOK has no 2D histogram (variable or log bins);
  contour lines from contourpy drawn as polylines / nested fill areas, as MINUIT contours
  were; matrix as filled boxes + ITX values; multipanel with `ZONE`; twin_y with the right
  axis drawn by hand; pie with PIE in cm, counter-clockwise from 3 o'clock). **P4** more PAW
  variants and LEGO/SURF views (truth only; no extractor yet).

### 3.3 Data → tables
- Random numeric tables: 2–8 columns, 3–20 rows, header with quantities and units,
  mixed precision, optional `value ± error`, optional scientific notation, optional
  multi-row headers later.
- Rendered with booktabs; the same cell values are stored as truth in both
  raw (float) and as-printed (string) form, since extraction is scored on what is printed.

## 4. Paper assembly (LaTeX)
- Jinja2 template → `main.tex`, randomised among a few layouts (one-column article,
  two-column, different fonts/sizes) to vary the extraction difficulty.
- Each figure and table placed in a float with a label and caption; a body paragraph
  refers to it (`Fig.~\ref{fig:3}`), which also tests reference resolution.
- Two variants built from the same `main.tex`, differing only in the graphics path:
  - **vector**: figures included as PDF.
  - **raster**: figures included as PNG (configurable dpi, e.g. 72/150/300) — tests
    the image-based extraction path.
- Third variant, in a later step (decision 2026-12-04): a fully **scanned** PDF, every page
  rasterised, with optional scan effects (slight rotation, blur, noise, JPEG artefacts, greyscale).
  Lynceus must eventually work on these too.
- Build with `latexmk -pdf` (available on this machine: pdflatex + latexmk present).

## 5. Output bundle and manifest

```
out/paper_000042/
  manifest.json            # the single entry point into the truth
  text/blocks.json         # ordered text blocks with roles
  text/paper.txt           # plain text of the whole paper
  text/llm_log.jsonl       # provider, model, prompt, response per block
  data/fig01.parquet|csv   # data per figure
  data/tab01.csv
  specs/fig01.json         # PlotSpec
  specs/tab01.json         # TableSpec
  figures/fig01.pdf, fig01.png
  latex/main.tex, tables/tab01.tex, ...
  paper_vector.pdf
  paper_raster.pdf
```

`manifest.json` (sketch):

```json
{
  "schema": "perdix/manifest/1",
  "perdix_version": "0.1.0",
  "seed": 42,
  "config_hash": "sha256:...",
  "topic": {"title": "...", "keywords": ["..."]},
  "text_provider": {"name": "acp", "agent": "claude-code", "model": "..."},
  "variants": {"vector": "paper_vector.pdf", "raster": {"file": "paper_raster.pdf", "dpi": 150}},
  "figures": [
    {"id": "fig01", "label": "fig:1", "kind": "hist_stacked", "style": "matplotlib",
     "spec": "specs/fig01.json", "data": "data/fig01.csv",
     "caption": "..."}
  ],
  "tables": [
    {"id": "tab01", "label": "tab:1", "spec": "specs/tab01.json",
     "data": "data/tab01.csv", "caption": "..."}
  ],
  "text": "text/blocks.json",
  "checksums": {"paper_vector.pdf": "sha256:..."}
}
```

No page or bounding-box truth (decision 2026-12-04): the goal is to reproduce the *data* behind
each figure and table on request, not the paper layout. Figures and tables are identified by
their label, number and caption.

## 6. Scoring extraction against truth
Lynceus writes its result in the same schema as the truth (`perdix/extraction/1`), so scoring is
a structured diff. `perdix score --truth out/paper_000042 --pred lynceus_out/` writes a JSON +
HTML report.

| Aspect | Metric |
|---|---|
| Matching | each extracted figure/table matched to its truth by number/label/caption; found/missed/spurious counts |
| Classification | plot kind correct (accuracy, confusion matrix) |
| Axes | labels/units string match; range and log/linear correct; calibration error of the axis mapping |
| Series data | line/markers: RMS and max deviation of y at truth x, normalised to the axis range; scatter: point matching (Hungarian / nearest neighbour) recall + mean distance |
| Histograms | bin edges match; per-bin relative error; χ²/ndf between truth and extracted |
| Stacked | per-component errors + legend–component assignment |
| 2D hist | per-cell error after colour-bar inversion, normalised |
| Pie | label match + absolute fraction error per slice |
| Error bars | coverage and size error |
| Tables | cell-level exact match on printed strings, numeric relative error, header/structure match (e.g. TEDS) |
| Text | character/word error rate per block, section order, caption-to-figure association |

Scores are reported per element, per paper, and aggregated over a corpus, split by
variant (vector vs raster vs dpi vs scanned) and by figure style, so we can see where accuracy is lost.
The main score is the data: how closely the extracted numbers reproduce the saved truth.

## 6b. Standalone items and inventory (added 2026-12-05)
- `perdix plot` and `perdix table` generate one figure or one table with its truth
  (`truth.json`, schemas `perdix/plot/1` and `perdix/table/1`), without a paper, so
  extractors can be built per element type. The paper pipeline calls the same code.
- Plot kinds register in `perdix.plots.registry`; `perdix list` and `docs/generators.md`
  keep the inventory of available and planned generators. Adding a kind = one module with
  `@register_plot` + moving it out of the planned list.

## 7. Milestones
1. Skeleton package, seeded RNG, config, manifest schema, `perdix generate` producing template text + one line plot + one table → LaTeX → both PDFs.
2. All seven plot types (matplotlib style) and table variations; determinism tests.
3. LLM text: content brief, TextProvider with ACP (default) and API backends, cache + log, number checks.
4. `perdix mcp` server (generate, truth, score); MCP sampling as an optional text provider.
5. Layout variation, corpus mode (`--n 500`).
6. Scoring module and report, with a trivial "oracle" extractor (reads truth) and a "null" extractor to validate the scorer.
7. More figure styles: `root` (real ROOT via PyROOT, done), `paw` (real PAW, P1-P4 in 3.2b), then `office`.
8. Fully scanned PDF variant with scan effects.
9. Hook into Lynceus CI: a fixed benchmark corpus + score regression tracking.

## 8. Choices

Decided (2026-12-04):
- Figures: pluggable styles; matplotlib first, ROOT-style (mplhep look, no real ROOT) and office-like later.
  Changed 2026-12-08 (Andi): real ROOT export via PyROOT instead of the mplhep look.
  Added 2026-12-20 (Andi): a `paw` style with real PAW output, run from the native
  jeffersonlab/cernlib Docker image (no image of our own).
- Text: LLM-generated. Default provider is a local coding agent driven over ACP (Agent Client Protocol); direct API as a fallback; MCP sampling optional. Perdix also offers an MCP server so agents can call it.
- Repo home: `github.com/niaux-dev` is the organization for all Daedalus repositories.
- Truth is about data, not layout: no page/bbox truth.
- Raster: figures only first; a fully scanned PDF variant in a later step.

Still open:
1. **Libs**: Python 3.10+, numpy, matplotlib, Jinja2, pydantic, `mcp` Python SDK; PyMuPDF/Pillow later for the scanned variant. Recommended.
2. **Seeding**: one master seed per paper with named child streams (numpy `SeedSequence.spawn`), so adding a new plot type does not change existing papers. Recommended.
3. **Data format**: CSV (simple, human-readable) vs Parquet (typed, compact) vs JSON. Recommend CSV for tables/series and JSON for specs; histograms as JSON with edges + counts.
4. **Extraction output schema**: should Perdix own the schema that Lynceus writes into (recommended), or should Lynceus define it?
