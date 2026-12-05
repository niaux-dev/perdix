# Perdix 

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
pytest
```

Each paper lands in `out/paper_<seed>/`:

| Path | Content |
|---|---|
| `manifest.json` | entry point: seed, config, topic, figures, tables, variants, checksums |
| `text/blocks.json`, `text/paper.txt`, `text/brief.json` | text truth (blocks with roles), plain text, the brief the text was written from |
| `data/figNN.csv`, `specs/figNN.json` | exact plotted data and the plot spec |
| `data/tabNN.csv`, `specs/tabNN.json` | table cells as printed, plus raw values |
| `figures/figNN.pdf`, `.png` | rendered figures |
| `latex/` | `main_vector.tex`, `main_raster.tex`, table sources |
| `paper_vector.pdf`, `paper_raster.pdf` | the two paper variants |
