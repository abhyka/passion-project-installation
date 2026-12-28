"""Make a page with every tested photo next to each model's description.

Usage: write_people_report.py RUN
The page is saved as data/RUN.html. Git ignores data/, so it stays on this computer.
"""

import html
import json
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parents[4] / "data"
FIELDS = ("doing", "clothing", "hair", "skin", "keywords")
MODELS_IN_TEST = 4

STYLE = """body{font:15px system-ui;margin:2rem;color:#1b1b1b;background:#fff}
article{border-top:1px solid #ccc;padding:1.5rem 0}
.row{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:1rem}
img{max-width:320px;border-radius:8px}h3{margin:.2rem 0;font-size:1rem}
section{background:#f5f5f5;border-radius:8px;padding:.8rem}dl{margin:.5rem 0}
dt{font-weight:600}dd{margin:0 0 .4rem}.key{background:#fff;border:1px solid #bbb;
border-radius:99px;padding:.1rem .5rem;margin:.1rem;display:inline-block}
table{border-collapse:collapse}td,th{padding:.3rem .8rem;border:1px solid #ccc}"""

# Remembers the ticks in this browser and counts them for each model.
SCRIPT = """const boxes=[...document.querySelectorAll('input')];
const count=()=>document.querySelectorAll('[data-total]').forEach(cell=>{
const mine=boxes.filter(b=>b.dataset.group===cell.dataset.total);
cell.textContent=mine.filter(b=>b.checked).length+' of '+mine.length});
boxes.forEach(b=>{b.checked=localStorage.getItem(b.id)==='1';
b.onchange=()=>{localStorage.setItem(b.id,b.checked?'1':'0');count()}});count();"""


def heading(result):
    family = "Qwen3.5 9B" if "qwen" in result["model"].lower() else "Gemma 4 E4B"
    return f"{family} in {'MLX' if result['backend'] == 'mlx' else 'Ollama'}"


def show(value):
    if isinstance(value, list):
        return "".join(f"<span class=key>{html.escape(str(v))}</span>" for v in value)
    return html.escape(str(value or "missing"))


def describe(answer, model, run):
    """One model's answer, with a tick box for each kind of information."""
    people = answer["people"]
    if people is None:
        return f"<p>Broken answer:</p><pre>{html.escape(answer['answer'])}</pre>"
    body = "" if people else "<p>No people found.</p>"
    for number, person in enumerate(people, 1):
        rows = "".join(f"<dt>{f}</dt><dd>{show(person.get(f))}</dd>" for f in FIELDS)
        body += f"<b>Person {number}</b><dl>{rows}</dl>"
    for check in ("people counted", *FIELDS):
        box = f"{run}|{answer['file']}|{model}|{check}"
        group = html.escape(f"{model}|{check}")
        body += (
            f"<label><input type=checkbox id='{html.escape(box)}' "
            f"data-group='{group}'> {check} right</label><br>"
        )
    return body


def write(run):
    """Write the page, also while a test is still running."""
    files = sorted((DATA / "results" / run).glob("*.json"))
    results = [json.loads(f.read_text()) for f in files]
    # In the order they were tested, so a new model never moves the columns.
    results.sort(key=lambda r: (r.get("started", ""), heading(r)))
    names = [heading(r) for r in results]

    checks = ("people counted", *FIELDS)
    totals = "<tr><th>Ticked as right</th>" + "".join(f"<th>{c}</th>" for c in checks)
    for name in names:
        cells = "".join(f"<td data-total='{name}|{c}'></td>" for c in checks)
        totals += f"</tr><tr><th>{name}</th>{cells}"

    articles = []
    longest = max(results, key=lambda r: len(r["answers"]))
    for i, first in enumerate(longest["answers"]):
        columns = ""
        for name, result in zip(names, results, strict=True):
            if i >= len(result["answers"]):
                columns += f"<section><h3>{name}</h3><p>Not tested yet.</p></section>"
                continue
            answer = result["answers"][i]
            assert answer["file"] == first["file"]
            columns += (
                f"<section><h3>{name}</h3><small>{answer['seconds']} s</small>"
                f"{describe(answer, name, run)}</section>"
            )
        articles.append(
            f"<article><h2>{first['action'].replace('_', ' ')}</h2>"
            f"<img src='har/train/{first['file']}' alt='Photo {first['file']}'>"
            f"<p><small>{first['file']}</small></p><div class=row>{columns}</div>"
            "</article>"
        )

    done = sum(len(r["answers"]) for r in results)
    planned = MODELS_IN_TEST * results[0]["photos_planned"]
    status = "Finished" if done >= planned else "Running, this page reloads by itself"
    reload = "" if done >= planned else "<meta http-equiv=refresh content=15>"
    page = f"""<!doctype html><html lang=en><meta charset=utf-8>{reload}
<title>{run}</title>
<style>{STYLE}</style><h1>View B: people in photos</h1>
<p><b>{status}: {done} of {planned} answers.</b></p>
<p>Private copy, do not publish. The photos show real people and belong to their makers.
Dataset: Human Action Recognition (HAR) Dataset by Meet Nagadia on Kaggle.
Licence: "Database: Open Database, Contents: © Original Authors".</p>
<p>Tick what a model got right. Your ticks are saved in this browser.</p>
<table>{totals}</tr></table>{"".join(articles)}<script>{SCRIPT}</script></html>"""
    out = DATA / f"{run}.html"
    out.write_text(page)


if __name__ == "__main__":
    write(sys.argv[1])
