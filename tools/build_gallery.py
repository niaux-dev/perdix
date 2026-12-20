"""Build the Perdix gallery site (GitHub Pages) from the examples the CI tests exported.

The tests write their checked bundles to $PERDIX_GALLERY_DIR/<category>/<kind>/ (see
tests/kind_checks.py); CI uploads that folder as the `gallery` artifact, and the Pages job
runs this script on it:

    python tools/build_gallery.py --gallery gallery/ --out _site/ \
        --commit "$GITHUB_SHA" --run-url "$RUN_URL"

The page lists every generator category (plots now, tables and more later) with its kinds
taken from the generator registries, so a kind without exported examples still shows up.
A new category = one entry in `categories()` and an export call in its tests.

Every example that carries a Mneme item (plots, since v1 of the Mneme output) is shown as a
Polyidus flip card: the figure on the front, the item's Mneme record on the back, turned by the
Polyidus icon. Polyidus is a gallery-only dependency (`pip install -e ".[gallery]"`); the
generator itself does not import it.

Figure styles: matplotlib examples come from the kind tests (<gallery>/<category>/<kind>/),
the other styles from their style tests (<gallery>/styles/<style>/<category>/<kind>/, written
by the `root` and `paw` CI jobs). Each kind card has one panel per style that has examples,
and the style chips switch between them; the switch at the top switches every card at once.
"""

from __future__ import annotations

import argparse
import html
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

import mneme
import polyidus

from perdix.inventory import PLANNED_PLOTS, PLANNED_STYLES
from perdix.plots.registry import all_plot_generators
from perdix.tables.registry import TABLE_GENERATORS

ASSETS = Path(__file__).resolve().parent.parent / "site" / "assets"
REPO = "https://github.com/niaux-dev/perdix"
EXAMPLES = 5  # per kind; tests/kind_checks.py exports this many (GALLERY_EXAMPLES)
DEFAULT_STYLE = "matplotlib"  # every kind has it; the kind tests export it
STYLE_TITLES = {"matplotlib": "matplotlib", "root": "ROOT", "paw": "PAW", "latex": "LaTeX"}
STYLE_ORDER = ["matplotlib", "root", "paw"]


def _style_title(style: str) -> str:
    return STYLE_TITLES.get(style, style)


def categories() -> list[dict]:
    """Every gallery category with its kinds, from the generator registries."""
    return [
        {"id": "plots", "title": "Plots",
         "blurb": "Single figures with their truth: the exact plotted data, the plot spec, "
                  "a vector PDF and a PNG. Command: <code>perdix plot --kind &lt;kind&gt;</code>.",
         "kinds": [{"kind": g.kind, "description": g.description, "data": g.data_format,
                    "styles": list(g.styles)} for g in all_plot_generators()],
         "planned": dict(PLANNED_PLOTS),
         "styles_planned": dict(PLANNED_STYLES)},
        {"id": "tables", "title": "Tables",
         "blurb": "Single tables with their truth: cells as printed, raw values, LaTeX source "
                  "and a cropped PDF/PNG. Command: <code>perdix table --kind &lt;kind&gt;</code>.",
         "kinds": [{"kind": t.kind, "description": t.description,
                    "data": "CSV: header + cells as printed; spec JSON with raw values, errors "
                            "and quantities; LaTeX (booktabs) source", "styles": ["latex"]}
                   for t in TABLE_GENERATORS.values()],
         "planned": {}, "styles_planned": {}},
    ]


def _mneme_item(bundle: Path, files: dict) -> tuple[dict | None, str | None]:
    """The bundle's Mneme item for the shown figure (JSON or Parquet), and its path in the bundle."""
    stem = Path(files["raster"]).stem
    for ext in ("json", "parquet"):
        path = bundle / "mneme" / f"{stem}.mneme.{ext}"
        if path.exists():
            item = mneme.read(path)
            return {"record": item.record, "description": item.description}, f"mneme/{path.name}"
    return None, None


def _example(bundle: Path, rel_root: str) -> dict | None:
    truth = json.loads((bundle / "truth.json").read_text())
    item = truth.get("figure") or truth.get("table") or {}
    files = item.get("files", {})
    if "raster" not in files:
        return None
    links = {"PNG": files["raster"]}
    if "vector" in files:
        links["PDF"] = files["vector"]
    for label, key in (("data", "data"), ("spec", "spec"), ("LaTeX", "latex")):
        if key in item:
            links[label] = item[key]
    links["truth"] = "truth.json"
    record, mneme_file = _mneme_item(bundle, files)
    if mneme_file:
        links["Mneme"] = mneme_file
    return {"seed": truth.get("seed"), "img": f"{rel_root}/{files['raster']}",
            "links": {k: f"{rel_root}/{v}" for k, v in links.items()},
            "choices": item.get("style_choices", {}), "item": record,
            "base": rel_root.rsplit("/", 1)[0]}


def _collect_style(root: Path, out: Path, style: str, found: dict) -> None:
    """Copy one style's exported bundles (<root>/<category>/<kind>/) into the site."""
    site = "examples" if style == DEFAULT_STYLE else f"examples/{style}"
    for cat_dir in sorted(p for p in root.iterdir() if p.is_dir() and p.name != "styles"):
        for kind_dir in sorted(p for p in cat_dir.iterdir() if p.is_dir()):
            src = json.loads((kind_dir / "source.json").read_text())
            examples = []
            for name in src["examples"]:
                rel = f"{site}/{cat_dir.name}/{kind_dir.name}/{name}"
                dest = out / rel
                shutil.copytree(kind_dir / name, dest, dirs_exist_ok=True)
                ex = _example(dest, rel)
                if ex:
                    examples.append(ex)
            found.setdefault(cat_dir.name, {}).setdefault(kind_dir.name, {})[style] = {
                "test": src["test"], "examples": examples}


def collect(gallery: Path, out: Path) -> dict:
    """Copy exported bundles into the site; return {category: {kind: {style: {test, examples}}}}."""
    found: dict = {}
    if not gallery.is_dir():
        return found
    _collect_style(gallery, out, DEFAULT_STYLE, found)
    styles = gallery / "styles"
    if styles.is_dir():
        for style_dir in sorted(p for p in styles.iterdir() if p.is_dir()):
            _collect_style(style_dir, out, style_dir.name, found)
    return found


def _style_key(style: str) -> tuple:
    return (STYLE_ORDER.index(style) if style in STYLE_ORDER else len(STYLE_ORDER), style)


def _e(s) -> str:
    return html.escape(str(s))


def _shots(kind: str, got: dict) -> str:
    shots = []
    for ex in got["examples"]:
        if ex["item"]:
            shots.append(_flip_card(kind, ex))
            continue
        links = " ".join(f'<a href="{_e(v)}">{_e(lbl)}</a>' for lbl, v in ex["links"].items())
        tip = "; ".join(f"{a}: {b}" for a, b in ex["choices"].items()) if isinstance(
            ex["choices"], dict) else ""
        shots.append(
            f'<figure><a class="shot" href="{_e(ex["img"])}" title="{_e(tip)}">'
            f'<img loading="lazy" src="{_e(ex["img"])}" alt="{_e(kind)} example, seed {_e(ex["seed"])}"></a>'
            f'<figcaption><span class="seed">seed {_e(ex["seed"])}</span>{links}</figcaption></figure>')
    return "".join(shots)


def _kind_card(cat: dict, k: dict, got: dict | None) -> str:
    """A kind with one panel of examples per figure style; the style chips switch panels."""
    kind = k["kind"]
    got = got or {}
    shown = sorted((s for s in k["styles"] if got.get(s, {}).get("examples")), key=_style_key)
    chips = []
    for s in sorted(k["styles"], key=_style_key):
        if s in shown and len(shown) > 1:
            chips.append(f'<button type="button" class="chip style" data-style="{_e(s)}" '
                         f'aria-pressed="{"true" if s == shown[0] else "false"}" '
                         f'title="show the {_e(_style_title(s))} examples">{_e(_style_title(s))}</button>')
        elif s in shown:
            chips.append(f'<span class="chip">{_e(_style_title(s))}</span>')
        else:
            chips.append(f'<span class="chip nodata" title="this style draws the kind, '
                         f'but the gallery has no examples of it yet">{_e(_style_title(s))}</span>')
    chips += [f'<span class="chip planned" title="planned: {_e(v)}">{_e(_style_title(s))}</span>'
              for s, v in cat["styles_planned"].items() if s not in k["styles"]]
    meta = f'<p class="data"><span>saved data</span> {_e(k["data"])}</p>' if k["data"] else ""
    if shown:
        panels = []
        for i, s in enumerate(shown):
            g = got[s]
            hint = ("Click the Polyidus icon on an example to turn it around and read its "
                    '<a href="https://github.com/niaux-dev/mneme">Mneme</a> record. '
                    if any(ex["item"] for ex in g["examples"]) else "")
            drawn = f" drawn by {_e(_style_title(s))}" if len(k["styles"]) > 1 else ""
            panels.append(
                f'<div class="panel" data-style="{_e(s)}"{"" if i == 0 else " hidden"}>'
                f'<div class="shots">{_shots(kind, g)}</div>'
                f'<p class="source">{hint}Examples{drawn} are the outputs checked by '
                f'<a href="{REPO}/blob/main/{_e(g["test"])}"><code>{_e(g["test"])}</code></a> in CI.</p></div>')
        body = "".join(panels)
        n = len(got[shown[0]]["examples"])
        per = f" per style" if len(shown) > 1 else ""
        status = f'<span class="count">{n} examples{per}</span>'
    else:
        body = '<p class="empty">No CI examples exported for this kind yet.</p>'
        status = '<span class="count none">no examples yet</span>'
    return (f'<article class="kind" id="{_e(cat["id"])}-{_e(kind)}">'
            f'<header><h3><code>{_e(kind)}</code></h3>{status}<div class="chips">{"".join(chips)}</div></header>'
            f'<p class="desc">{_e(k["description"])}</p>{meta}{body}</article>')


def _flip_card(kind: str, ex: dict) -> str:
    """A Polyidus card: the PNG in front, the Mneme record behind the Polyidus icon."""
    base = ex["base"]  # examples/<category>/<kind>; record links are relative to the bundles' parent

    def link_href(rel: str, target: str) -> str | None:
        return f"{base}/{target}" if rel == "rendered_as" and not target.startswith("mneme:") else None

    note = " ".join(f'<a href="{_e(v)}">{_e(lbl)}</a>' for lbl, v in ex["links"].items()
                    if lbl in ("PNG", "PDF", "data", "Mneme"))
    return polyidus.card(ex["item"], figure=ex["img"], href=ex["img"], title=f"seed {ex['seed']}",
                         alt=f"{kind} example, seed {ex['seed']}", note=note,
                         downloads=list(ex["links"].items()), link_href=link_href)


def _logo() -> str:
    """The Perdix lockups from the Daedalus logo pack, inlined so they show wherever the page is served."""
    def svg(theme):
        text = (ASSETS / f"perdix-logo-{theme}.svg").read_text()
        return text[text.index("<svg"):].replace(
            "<svg ", '<svg role="img" aria-label="Perdix, Daedalus generation" ', 1)
    return f'<div class="logo light">{svg("light")}</div><div class="logo dark">{svg("dark")}</div>'


def render(found: dict, commit: str, run_url: str) -> str:
    cats = categories()
    nav, sections = [], []
    total_kinds = total_ex = 0
    for cat in cats:
        got = found.get(cat["id"], {})
        n_ex = sum(len(st["examples"]) for v in got.values() for st in v.values())
        total_kinds += len(cat["kinds"])
        total_ex += n_ex
        kinds_nav = "".join(f'<a href="#{cat["id"]}-{_e(k["kind"])}">{_e(k["kind"])}</a>'
                            for k in cat["kinds"])
        nav.append(f'<div class="navcat"><a class="navtitle" href="#{cat["id"]}">{_e(cat["title"])}'
                   f' <span>{len(cat["kinds"])}</span></a><div class="navkinds">{kinds_nav}</div></div>')
        cards = "".join(_kind_card(cat, k, got.get(k["kind"])) for k in cat["kinds"])
        planned = ""
        if cat["planned"]:
            planned = "<h4>Planned</h4><ul class='planned'>" + "".join(
                f"<li><code>{_e(k)}</code> {_e(v)}</li>" for k, v in cat["planned"].items()) + "</ul>"
        sections.append(
            f'<section class="category" id="{cat["id"]}"><div class="cathead"><h2>{_e(cat["title"])}</h2>'
            f'<span class="catcount">{len(cat["kinds"])} kind{"s" if len(cat["kinds"]) != 1 else ""} · {n_ex} CI examples</span></div>'
            f'<p class="blurb">{cat["blurb"]}</p>{cards}{planned}</section>')
    built = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    short = commit[:7] if commit else "local"
    commit_link = f'<a href="{REPO}/commit/{_e(commit)}">{_e(short)}</a>' if commit else short
    run_link = f' · <a href="{_e(run_url)}">CI run</a>' if run_url else ""
    return TEMPLATE.format(logo=_logo(), card_assets=polyidus.assets(), nav="".join(nav), sections="".join(sections), kinds=total_kinds,
                           examples=total_ex, ncat=len(cats), built=built,
                           commit=commit_link, run=run_link, repo=REPO,
                           switch=_style_switch(found), script=SCRIPT)


def _style_switch(found: dict) -> str:
    """The page-wide style switch: one button per style with examples, and how many kinds each has."""
    counts: dict[str, int] = {}
    for kinds in found.values():
        for styles in kinds.values():
            for s, g in styles.items():
                if g["examples"]:
                    counts[s] = counts.get(s, 0) + 1
    if len(counts) < 2:
        return ""
    buttons = "".join(
        f'<button type="button" data-style="{_e(s)}" aria-pressed="{"true" if s == DEFAULT_STYLE else "false"}">'
        f'{_e(_style_title(s))} <span>{counts[s]}</span></button>'
        for s in sorted(counts, key=_style_key))
    return (f'<div class="switch" role="group" aria-label="Figure style">'
            f'<span class="label">figure style</span>{buttons}</div>'
            '<p class="switchnote">Each kind shows the style picked here where it has examples in '
            'that style; the chips on a card switch that card alone.</p>')


def missing(found: dict, styles=()) -> list[str]:
    """Registered kinds without EXAMPLES gallery examples, as 'category/kind (n)': in the default
    style for every kind, and in each of `styles` for the kinds that declare that style."""
    out = []
    for cat in categories():
        for k in cat["kinds"]:
            got = found.get(cat["id"], {}).get(k["kind"], {})
            n = len(got.get(DEFAULT_STYLE, {}).get("examples", []))
            if n < EXAMPLES:
                out.append(f"{cat['id']}/{k['kind']} ({n})")
            for s in styles:
                if s in k["styles"] and s != DEFAULT_STYLE:
                    n = len(got.get(s, {}).get("examples", []))
                    if n < EXAMPLES:
                        out.append(f"{cat['id']}/{k['kind']} [{s}] ({n})")
    return out


def build(gallery: Path, out: Path, commit: str = "", run_url: str = "", strict: bool = False,
          styles=()) -> Path:
    """Write the site; with strict, fail unless every registered kind has EXAMPLES examples
    (in matplotlib, and in each of `styles` that the kind declares)."""
    found = collect(gallery, out)
    gaps = missing(found, styles)
    if strict and gaps:
        raise SystemExit("gallery incomplete, these kinds' tests exported fewer than "
                         f"{EXAMPLES} examples: " + ", ".join(gaps))
    out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ASSETS, out / "assets", dirs_exist_ok=True)
    (out / "index.html").write_text(render(found, commit, run_url))
    (out / ".nojekyll").write_text("")
    return out / "index.html"


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Perdix · generator gallery</title>
<link rel="icon" href="assets/perdix-icon.svg" type="image/svg+xml">
<style>
:root {{ --ink:#282C30; --muted:#5F676F; --line:#D9DDE1; --accent:#F57816; --paper:#FFFFFF;
        --card:#F6F7F8; --mono:"IBM Plex Mono", ui-monospace, SFMono-Regular, Menlo, monospace; }}
@media (prefers-color-scheme: dark) {{
  :root {{ --ink:#F1F3F5; --muted:#AAB4BE; --line:#2A2F36; --accent:#FF891C; --paper:#101318; --card:#171B21; }}
}}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--paper); color:var(--ink);
       font:15px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }}
a {{ color:inherit; text-decoration-color:var(--accent); text-underline-offset:2px; }}
code {{ font-family:var(--mono); font-size:.92em; }}
.top {{ border-bottom:1px solid var(--line); }}
.top .inner {{ max-width:1240px; margin:0 auto; padding:28px 24px 22px; display:flex; gap:28px; align-items:center; flex-wrap:wrap; }}
.logo svg {{ height:150px; width:auto; display:block; }}
.logo.dark {{ display:none; }}
@media (prefers-color-scheme: dark) {{ .logo.light {{ display:none; }} .logo.dark {{ display:block; }} }}
.top h1 {{ margin:0 0 6px; font-size:28px; font-weight:600; letter-spacing:.01em; }}
.top p {{ margin:0; color:var(--muted); max-width:640px; }}
.stats {{ display:flex; gap:22px; margin-top:14px; font-family:var(--mono); font-size:13px; color:var(--muted); }}
.stats b {{ color:var(--ink); font-size:20px; display:block; font-weight:500; }}
.stats .rule {{ width:28px; height:2px; background:var(--accent); align-self:center; }}
.layout {{ max-width:1240px; margin:0 auto; padding:0 24px; display:grid; grid-template-columns:200px 1fr; gap:32px; }}
nav {{ position:sticky; top:0; align-self:start; padding:24px 0; max-height:100vh; overflow:auto; font-size:13px; }}
.navcat {{ margin-bottom:18px; }}
.navtitle {{ display:block; font-weight:600; text-decoration:none; margin-bottom:4px; }}
.navtitle span {{ font-family:var(--mono); color:var(--muted); font-weight:400; }}
.navkinds a {{ display:block; font-family:var(--mono); color:var(--muted); text-decoration:none; padding:1px 0 1px 10px; border-left:1px solid var(--line); }}
.navkinds a:hover {{ color:var(--ink); border-left-color:var(--accent); }}
main {{ padding:24px 0 60px; min-width:0; }}
.cathead {{ display:flex; align-items:baseline; gap:14px; border-bottom:2px solid var(--ink); padding-bottom:6px; }}
.cathead h2 {{ margin:0; font-size:22px; }}
.catcount {{ font-family:var(--mono); font-size:13px; color:var(--muted); }}
.blurb {{ color:var(--muted); margin:10px 0 18px; }}
.category {{ margin-bottom:44px; }}
.kind {{ background:var(--card); border:1px solid var(--line); border-radius:8px; padding:16px 18px; margin-bottom:16px; }}
.kind header {{ display:flex; align-items:center; gap:12px; flex-wrap:wrap; }}
.kind h3 {{ margin:0; font-size:17px; }}
.kind h3 code {{ border-left:3px solid var(--accent); padding-left:8px; font-size:16px; }}
.count {{ font-family:var(--mono); font-size:12px; color:var(--muted); }}
.count.none {{ color:var(--accent); }}
.chips {{ margin-left:auto; display:flex; gap:6px; }}
.chip {{ font-family:var(--mono); font-size:11px; border:1px solid var(--ink); border-radius:99px; padding:1px 8px; }}
.chip.planned {{ border-style:dashed; color:var(--muted); border-color:var(--muted); }}
.chip.nodata {{ color:var(--muted); border-color:var(--muted); }}
button.chip {{ background:none; color:var(--ink); cursor:pointer; font-family:var(--mono); }}
button.chip:hover {{ border-color:var(--accent); }}
button.chip[aria-pressed="true"] {{ background:var(--ink); color:var(--paper); border-color:var(--ink); }}
.switch {{ display:inline-flex; align-items:center; gap:0; margin-top:16px; border:1px solid var(--line); border-radius:6px; overflow:hidden; font-family:var(--mono); font-size:13px; }}
.switch .label {{ padding:5px 10px; color:var(--muted); border-right:1px solid var(--line); font-size:11px; text-transform:uppercase; letter-spacing:.08em; }}
.switch button {{ background:none; border:0; border-right:1px solid var(--line); color:var(--ink); font:inherit; padding:5px 12px; cursor:pointer; }}
.switch button:last-child {{ border-right:0; }}
.switch button span {{ color:var(--muted); font-size:11px; }}
.switch button:hover {{ background:var(--card); }}
.switch button[aria-pressed="true"] {{ background:var(--ink); color:var(--paper); box-shadow:inset 0 -3px 0 var(--accent); }}
.switch button[aria-pressed="true"] span {{ color:inherit; opacity:.7; }}
.switchnote {{ font-size:12px !important; margin-top:6px !important; }}
.desc {{ margin:8px 0 4px; }}
.data {{ margin:0 0 12px; font-size:13px; color:var(--muted); }}
.data span {{ font-family:var(--mono); font-size:11px; text-transform:uppercase; letter-spacing:.08em; margin-right:6px; }}
.shots {{ align-items:start; display:grid; grid-template-columns:repeat(5, minmax(0,1fr)); gap:10px; }}
@media (max-width:1000px) {{ .shots {{ grid-template-columns:repeat(3, minmax(0,1fr)); }} .layout {{ grid-template-columns:1fr; }} nav {{ display:none; }} }}
@media (max-width:600px) {{ .shots {{ grid-template-columns:repeat(2, minmax(0,1fr)); }} }}
figure {{ margin:0; }}
.shot {{ display:flex; align-items:center; justify-content:center; background:#fff; border:1px solid var(--line); border-radius:4px; aspect-ratio:4/3; overflow:hidden; }}
.shot:hover {{ border-color:var(--accent); }}
.shot img {{ max-width:100%; max-height:100%; display:block; }}
figcaption {{ font-family:var(--mono); font-size:11px; color:var(--muted); margin-top:4px; display:flex; flex-wrap:wrap; gap:2px 8px; }}
figcaption .seed {{ color:var(--ink); }}
.shots .pcard-fig {{ flex:none; aspect-ratio:4/3; }}
.shots .pcard-front > footer {{ gap:2px 7px; }}
.source, .empty {{ font-size:12px; color:var(--muted); margin:10px 0 0; }}
.planned li {{ color:var(--muted); }}
body > footer {{ border-top:1px solid var(--line); color:var(--muted); font-size:12px; font-family:var(--mono); }}
body > footer .inner {{ max-width:1240px; margin:0 auto; padding:16px 24px; }}
</style>
</head>
<body>
{card_assets}<div class="top"><div class="inner">
  {logo}
  <div>
    <h1>Generator gallery</h1>
    <p>What Perdix can generate today, category by category, with five examples per kind.
       Every example is an output of that kind's CI test, rebuilt on each merge to main,
       so the page shows exactly what the tests checked.</p>
    <div class="stats"><div><b>{ncat}</b>categories</div><div><b>{kinds}</b>generator kinds</div>
      <div><b>{examples}</b>CI examples</div><span class="rule"></span>
      <div><a href="{repo}">niaux-dev/perdix</a><br><a href="{repo}/blob/main/docs/generators.md">inventory</a></div></div>
    {switch}
  </div>
</div></div>
<div class="layout">
<nav>{nav}</nav>
<main>{sections}</main>
</div>
<footer><div class="inner">DAEDALUS · PERDIX — built {built} from {commit}{run}</div></footer>
{script}
</body>
</html>
"""


# Style switching: a card's chips show that card's panel for the style; the page-wide switch shows
# the style on every card that has it (others keep theirs) and is kept in the URL (?style=root)
# so a link opens the same view. Without JavaScript every card shows its matplotlib panel.
SCRIPT = """<script>
(() => {
  const show = (card, style) => {
    const panels = card.querySelectorAll(".panel");
    if (![...panels].some(p => p.dataset.style === style)) return;
    panels.forEach(p => { p.hidden = p.dataset.style !== style; });
    card.querySelectorAll("button.chip.style").forEach(b =>
      b.setAttribute("aria-pressed", String(b.dataset.style === style)));
  };
  const showAll = (style, keep) => {
    document.querySelectorAll("article.kind").forEach(c => show(c, style));
    document.querySelectorAll(".switch button").forEach(b =>
      b.setAttribute("aria-pressed", String(b.dataset.style === style)));
    if (keep) {
      const url = new URL(location.href);
      if (style === "matplotlib") url.searchParams.delete("style"); else url.searchParams.set("style", style);
      history.replaceState(null, "", url);
    }
  };
  document.addEventListener("click", ev => {
    const chip = ev.target.closest("button.chip.style");
    if (chip) { show(chip.closest("article.kind"), chip.dataset.style); return; }
    const sw = ev.target.closest(".switch button");
    if (sw) showAll(sw.dataset.style, true);
  });
  const start = new URLSearchParams(location.search).get("style");
  if (start && document.querySelector(`.switch button[data-style="${CSS.escape(start)}"]`)) showAll(start, false);
})();
</script>"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gallery", type=Path, default=Path("gallery"),
                    help="folder the tests exported to (PERDIX_GALLERY_DIR)")
    ap.add_argument("--out", type=Path, default=Path("_site"))
    ap.add_argument("--commit", default="")
    ap.add_argument("--run-url", default="")
    ap.add_argument("--strict", action="store_true",
                    help=f"fail unless every registered kind has {EXAMPLES} examples (CI)")
    ap.add_argument("--require-style", action="append", default=[], metavar="STYLE",
                    help="with --strict, also require the examples of this figure style for "
                         "every kind that declares it (repeatable; CI: root, paw)")
    args = ap.parse_args(argv)
    print(build(args.gallery, args.out, args.commit, args.run_url, args.strict, args.require_style))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
