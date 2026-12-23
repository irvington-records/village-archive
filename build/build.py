#!/usr/bin/env python3
"""Build the static site from data/ into site/. Standard library only.

  python3 build/build.py && npx -y pagefind@1.3.0 --site site
"""
import html, json, os, re, shutil
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA, SITE, STATIC = (os.path.join(ROOT, d) for d in ("data", "site", "build/static"))
SITE_NAME = "Irvington Village Board Records Archive"
SCHOOLS = "https://irvington-records.github.io/schools-archive/"
REPO = "https://github.com/irvington-records/village-archive"
KIND = {"packet": "Agenda packet", "agenda": "Agenda", "minutes": "Minutes", "video": "Meeting transcript"}
ORDER = {"minutes": 0, "agenda": 1, "packet": 2, "video": 3}
JS = '<script src="{}static/browse.js" defer></script>'
e = html.escape


def page(title, body, depth, head=""):
    up = "../" * depth
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} · {SITE_NAME}</title>
<link rel="stylesheet" href="{up}static/site.css">{head}</head><body>
<header class="top"><a class="brand" href="{up}index.html">{SITE_NAME}</a>
<nav><a href="{up}index.html">Search</a><a href="{up}meetings.html">Meetings</a><a href="{up}about.html">About</a><a href="{SCHOOLS}">Schools archive</a></nav></header>
<main>{body}</main>
<footer>Unofficial, volunteer-run archive of public records. Not affiliated with the Village of Irvington. <a href="{up}about.html">About &amp; corrections</a></footer>
</body></html>"""


def write(rel, text):
    p = os.path.join(SITE, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)


def paras(t):
    return "".join(f"<p>{e(p.strip(chr(10)))}</p>" for p in re.split(r"\n\s*\n", t) if p.strip())


def body_html(r):
    with open(os.path.join(DATA, "text", r["text"]), encoding="utf-8", errors="replace") as f:
        t = f.read()
    if r["kind"] == "video":
        out = []
        for m in re.finditer(r"\[(\d\d):(\d\d):(\d\d)\] (.*)", t):
            s = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3])
            out.append(f'<h4 id="t{s}"><a href="{e(r["url"])}&amp;t={s}s" rel="noopener">▶ {m[1]}:{m[2]}:{m[3]}</a></h4><p>{e(m[4])}</p>')
        return f'<div data-pagefind-body class="transcript">{"".join(out)}</div>' if out else '<p class="note">No transcript is available for this video yet.</p>'
    parts = re.split(r"(?m)^\[page (\d+)\]\n", t)
    if len(parts) == 1:
        inner = paras(t)
    else:
        inner = paras(parts[0]) + "".join(
            f'<h4 class="pg" id="p{n}"><a href="{e(r["url"])}#page={n}" rel="noopener">Page {n}</a></h4>{paras(b)}' for n, b in zip(parts[1::2], parts[2::2]))
    return f'<div data-pagefind-body class="doc">{inner}</div>'


def main():
    rows = [json.loads(l) for l in open(os.path.join(DATA, "catalog.jsonl"), encoding="utf-8")]
    if os.path.exists(SITE):
        shutil.rmtree(SITE)
    shutil.copytree(STATIC, os.path.join(SITE, "static"))
    by_date = defaultdict(list)
    for r in rows:
        r["href"] = f"d/{r['id']}.html"
        by_date[r["date"]].append(r)
    for r in rows:
        y, d = r["date"][:4], r["date"]
        back = f"browse/{y or 'undated'}.html" + (f"#d{d}" if d else "")
        same = [s for s in sorted(by_date[d], key=lambda s: ORDER[s["kind"]]) if d and s is not r]
        filt = "".join(f'<span hidden data-pagefind-filter="{k}">{e(v)}</span>' for k, v in
                       (("type", KIND[r["kind"]]), ("year", y)) if v)
        warn = ""
        if r["kind"] == "video":
            warn = ('<p class="warn">Automatic captions from YouTube. They contain errors, especially in names and numbers, and do not say who is '
                    'speaking. Click any timestamp to hear the original.</p>')
        also = ('<p class="note">Same meeting: ' + " · ".join(f'<a href="../../{s["href"]}">{e(KIND[s["kind"]])}</a>' for s in same) + "</p>") if same else ""
        title = r["title"]
        write(r["href"], page(f"{title} {d}", f'<article><p class="crumbs"><a href="../../meetings.html">Meetings</a> › <a href="../../{back}">{y or "Undated"}</a></p>'
              f'<h1 data-pagefind-meta="title">{e(title)}{" (" + d + ")" if d and d not in title else ""}</h1>'
              f'<p class="meta"{f" data-pagefind-sort=date:{d}" if d else ""}><span data-pagefind-meta="date">{d or "undated"}</span> · {KIND[r["kind"]]}</p>'
              f'<p class="links"><a href="{e(r["url"])}" rel="noopener">{"Watch on YouTube" if r["kind"] == "video" else "Official original"}</a></p>'
              f'{filt}{also}{warn}{body_html(r)}</article>', 2))
    years = defaultdict(list)
    for d in by_date:
        years[d[:4] or "undated"].append(d)
    order = sorted((y for y in years if y != "undated"), reverse=True) + (["undated"] if "undated" in years else [])
    for y in order:
        recs = [r for d in years[y] for r in by_date[d]]
        nav = " ".join(f'<a href="{x}.html"{" aria-current=page" if x == y else ""}>{x}</a>' for x in order)
        out = [f'<p class="crumbs"><a href="../meetings.html">Meetings</a></p><h1>Village Board records, {y}</h1><p class="years">{nav}</p>',
               f'<p class="bfilter"><input type="search" id="bf" placeholder="Filter these {len(recs):,} records by title" aria-label="Filter by title"> <span id="bfn"></span></p>']
        for d in sorted(years[y], reverse=True):
            out.append(f'<section class="grp mtg" id="d{d}"><h2><span class="d">{d or "Undated"}</span></h2><ul class="blist items">')
            for r in sorted(by_date[d], key=lambda r: (ORDER[r["kind"]], r["title"])):
                out.append(f'<li><a href="../{r["href"]}">{"▶ " if r["kind"] == "video" else ""}{e(r["title"])}</a> <span class="k">{KIND[r["kind"]].lower()}</span></li>')
            out.append("</ul></section>")
        write(f"browse/{y}.html", page(f"Village Board records {y}", "".join(out), 1, JS.format("../")))
    cards = []
    decades = defaultdict(list)
    for y in order:
        decades[y[:3] + "0s" if y != "undated" else "Undated"].append(y)
    for dec, ys in decades.items():
        n = sum(len(by_date[d]) for y in ys for d in years[y])
        cards.append(f'<section class="card"><h2>{dec}</h2><p class="note">{n:,} record{'s' if n != 1 else ''}</p><p class="chips">' + " ".join(
            f'<a href="browse/{y}.html">{y}<span class="n">{sum(len(by_date[d]) for d in years[y])}</span></a>' for y in ys) + "</p></section>")
    write("meetings.html", page("Meetings", '<h1>Village Board meetings by year</h1><p>Minutes, agendas, agenda packets and video transcripts, grouped by meeting date. '
                                f'To find something specific, <a href="index.html">search</a> instead.</p><div class="cards">{"".join(cards)}</div>', 0))
    c = defaultdict(int); first = defaultdict(lambda: "9999")
    for r in rows:
        c[r["kind"]] += 1
        if r["date"]:
            first[r["kind"]] = min(first[r["kind"]], r["date"][:4])
    stats = " · ".join(f"{c[k]:,} {lab} since {first[k]}" for k, lab in (("minutes", "sets of minutes"), ("agenda", "agendas"), ("packet", "full agenda packets"), ("video", "meeting videos")) if c[k])
    here = os.path.join(ROOT, "build")
    sub = {"{{STATS}}": stats, "{{REPO}}": REPO, "{{SCHOOLS}}": SCHOOLS, "{{N}}": f"{len(rows):,}", "{{Y_MIN}}": first["minutes"],
           "{{Y_AG}}": first["agenda"], "{{Y_VID}}": first["video"]}
    for name, title, head in (("index", "Search", '<link rel="stylesheet" href="pagefind/pagefind-ui.css"><script src="pagefind/pagefind-ui.js"></script>'), ("about", "About", "")):
        t = open(os.path.join(here, name + ".tpl.html"), encoding="utf-8").read()
        for k, v in sub.items():
            t = t.replace(k, v)
        write(name + ".html", page(title, t, 0, head))
    print(f"built {len(rows)} pages, {len(by_date)} meeting dates")


if __name__ == "__main__":
    main()
