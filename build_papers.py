#!/usr/bin/env python3
"""Collect the dictated papers, stamp them with the Perry Dime Publications signature, and build PDFs.

For each paper in PAPERS:
  - read the original HTML from its home repo (never modified),
  - add the Perry Dime header (kicker, author and date, publisher line, logo) and footer
    unless the paper already carries them,
  - embed the logo and any local images so the HTML is self-contained,
  - write source/publications-prose/papers/<slug>/<slug>.html and render <slug>.pdf with weasyprint,
  - copy both to docs/assets/papers/ for the site.
It also writes source/publications-prose/papers/Papers-Summary.csv, which upsert_papers.py reads.

Run: python3 build_papers.py [slug ...]   (no args builds all)
"""
import base64, csv, html, mimetypes, re, shutil, subprocess, sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent.resolve()
OUT = HERE / "source/publications-prose/papers"
DOCS = HERE / "docs/assets/papers"
LOGO = Path("/Users/jefferson/000_coderepo/01_perrydime-repo/pub.perrydime.com/any-doc/logo-square.jpg")
C = "/Users/jefferson/000_coderepo/"
PD = C + "01_perrydime-repo/posterity/"

# slug, date, doc type, title, subtitle, source path
PAPERS = [
    ("2026-12-29_Will-to-Legitimize", "2026-12-29", "Satirical Essay", "The Will to Legitimize",
     "A fourth law, a Christmas vote, and a very well-chosen library",
     PD + "philosophy/will-to-legitimize/2026-12-29_Will-to-Legitimize.html"),
    ("2026-12-16_Procuring-What-You-Value", "2026-12-16", "Thought Piece", "Procuring What You Value", None,
     C + "04_integralmass-repo/value.integralmass.com/000_value_thought-piece/2026-12-16_Procuring-What-You-Value_Thought-Piece.html"),
    ("2026-12-02_Culture-Codes", "2026-12-02", "One-Page Note", "Culture Codes about Generational Wealth", None,
     PD + "legacy/culture-codes/2026-12-02_Culture-Codes.html"),
    ("2026-11-27_MIND_Log4AI_White-Paper", "2026-11-27", "White Paper", "The Municipal Information New Deal (MIND)", None,
     C + "00_riskrunners-repo/riskrunners/models/mind/2026-11-27_MIND_Log4AI_White-Paper.html"),
    ("2026-11-23_The-Last-Will-Be-First_White-Paper", "2026-11-23", "White Paper",
     "The Last Will Be First and the First Will Be Last", None,
     C + "00_riskrunners-repo/health.riskrunners.com/paper/The-Last-Will-Be-First_White-Paper.html"),
    ("2026-09-26_Responsibility-Futures_White-Paper", "2026-09-26", "Working Paper",
     "Pricing the Line Item", "Responsibility Futures as a Supply-Chain of Behavior",
     C + "05_richards-repo/richards.estate/strategy/item-assure-strategy/responsibility-futures/2026-09-26_Responsibility-Futures_WhitePaper.html"),
    ("2026-09-26_Supply-Chains-for-Responsibility", "2026-09-26", "Thought Piece", "Supply Chains for Responsibility",
     "Where inventory mathematics meets the responsibility ratio",
     C + "05_richards-repo/richards.estate/strategy/item-assure-strategy/responsibility-futures/2026-09-26_Supply-Chains-for-Responsibility.html"),
    ("2026-09-20_LLM-Psychology", "2026-09-20", "Thought Piece", "Separating the Wheat From the Chaff", None,
     PD + "writings/003_Thoughts/2026-09-20_LLM-Psychology.html"),
    ("2026-09-15_Measures-of-Class", "2026-09-15", "Thought Piece", "Measures of Class", None,
     PD + "writings/003_Thoughts/2026-09-15_Class-Narrative.html"),
    ("2026-09-08_Movie-Rationale", "2026-09-08", "Rationale", "The Panel and the Lens", "A Movie Rationale",
     PD + "writings/003_Thoughts/2026-09-08_Movie-Rationale.html"),
    ("2026-09-05_The-Five-Respects", "2026-09-05", "Reference Document", "The Five Respects", None,
     PD + "philosophy/5-respects/5-respects.html"),
    ("2026-08-16_American-Impotence-Epidemic", "2026-08-16", "White Paper", "The American Impotence Epidemic",
     "A Study of Systemic Male Disempowerment",
     "/Users/jefferson/02_jefferson.cloud/08_impotence/2026-08-16_American-Impotence-Epidemic-WhitePaper.html"),
    ("2026-07-26_Gradient-of-Separation", "2026-07-26", "Meditation", "The Gradient of Separation", None,
     PD + "philosophy/Rationale-Jefferson.cloud/2026-07-26_Gradient-Meditation.html"),
    ("2026-07-25_Rationale-for-Jefferson-Cloud", "2026-07-25", "White Paper", "The Rationale for Jefferson.cloud", None,
     PD + "philosophy/Rationale-Jefferson.cloud/2026-07-25_Rationale-Jefferson.cloud-WhitePaper.html"),
]

STAMP_CSS = """<style id="pdp-stamp-css">
.pdp-stamp{display:flex;gap:1.2rem;align-items:center;justify-content:space-between;max-width:820px;margin:1.5rem auto 1.2rem;padding:0 1.5rem 1rem;border-bottom:3px double #1b1f27;font:.82rem/1.5 system-ui,-apple-system,sans-serif;color:#5b6472}
.pdp-stamp .pdp-k{font-weight:600;font-size:.72rem;letter-spacing:.18em;text-transform:uppercase;color:#8a1c2b;margin-bottom:.3rem}
.pdp-stamp a{color:#1f4e79}
.pdp-stamp img{width:84px;height:84px;border-radius:50%;flex:none}
.pdp-foot{max-width:820px;margin:3rem auto 2rem;padding:1rem 1.5rem 0;border-top:1px solid #d9dde3;font:.8rem/1.5 system-ui,-apple-system,sans-serif;color:#5b6472}
.pdp-foot a{color:#1f4e79}
@media(max-width:640px){.pdp-stamp{padding:0 1rem .8rem}.pdp-stamp img{width:60px;height:60px}}
.pdp-stamp a,.pdp-foot a{white-space:nowrap}
@media print{.pdp-stamp,.pdp-foot{padding-left:.4rem;padding-right:.4rem}.pdp-stamp img{width:72px;height:72px}}
</style>"""


def data_uri(p: Path) -> str:
    mime = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def long_date(d):
    y, m, dd = map(int, d.split("-"))
    return date(y, m, dd).strftime("%B %-d, %Y")


def text(fragment):
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()
    return re.sub(r"\(\s+", "(", re.sub(r"\s+([,.;:!?)’”])", r"\1", t))


# Hand-picked summaries where the first paragraph is a dedication or greeting.
SUMMARY = {
    "2026-12-02_Culture-Codes": (
        "A note after a friend's visit. I said that $100,000 a year does not cut it for a W-2 employee in Arizona, "
        "and he asked what my rent is. We used the same words, \"income\" and \"enough,\" and meant different things. "
        "Overlapping language is not overlapping culture, and generational wealth starts with noticing the difference."),
}


def summary(s):
    m = re.search(r'class="abstract".*?<p[^>]*>(.*?)</p>', s, re.S)
    if not m:
        body = s[s.find("<body"):]
        body = re.sub(r"<(header|nav|style|script|footer)\b.*?</\1>", "", body, flags=re.S)
        paras = [text(p) for p in re.findall(r"<p[^>]*>(.*?)</p>", body, re.S)]
        paras = [p for p in paras if len(p) > 120]
        if not paras:
            return ""
        t = paras[0]
    else:
        t = text(m.group(1))
    if len(t) > 420:
        t = t[:420].rsplit(" ", 1)[0] + "…"
    return t


def subtitle(s):
    m = re.search(r'class="subtitle"[^>]*>(.*?)</p>', s, re.S)
    if not m:
        return ""
    t = text(m.group(1))
    return t if len(t) <= 160 else t[:160].rsplit(" ", 1)[0] + "…"


def stamp(s, doctype, d):
    logo = data_uri(LOGO)
    has_logo = 'class="logo"' in s
    has_foot = bool(re.search(r"<footer[^>]*>.*?Perry Dime Publications", s, re.S))
    head = (f'<div class="pdp-stamp"><div><div class="pdp-k">Perry Dime Publications · {doctype}</div>'
            f'Jefferson Richards · {long_date(d)}<br>Published by Perry Dime Publications, a division of Richards Plus, LLC · '
            f'<a href="https://www.perrydime.com">www.perrydime.com</a></div>'
            f'<a href="https://www.perrydime.com"><img src="{logo}" alt="Perry Dime Publications"></a></div>')
    foot = (f'<div class="pdp-foot"><strong>Perry Dime Publications</strong>, a division of Richards Plus, LLC · '
            f'<a href="https://www.perrydime.com">www.perrydime.com</a><br>© {d[:4]} Perry Dime Publications. All rights reserved.<br>'
            f'Prepared {long_date(d)} from a dictated narrative. This paper is a thought piece. '
            f'It is not medical, legal, tax, insurance or investment advice.</div>')
    if not (has_logo and has_foot):
        s = s.replace("</head>", STAMP_CSS + "\n</head>", 1)
    if not has_logo:
        s = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + "\n" + head, s, count=1)
    if not has_foot:
        i = s.rfind("</body>")
        s = s[:i] + foot + "\n" + s[i:]
    return s.replace("{{LOGO}}", logo)


def inline_images(s, base: Path):
    def rep(m):
        ref = m.group(2)
        p = base / ref
        if ref.startswith(("data:", "http:", "https:")) or not p.is_file():
            return m.group(0)
        return m.group(1) + data_uri(p) + m.group(3)
    return re.sub(r'(<img[^>]*?\ssrc=")([^"]+)(")', rep, s)


def main():
    only = set(sys.argv[1:])
    OUT.mkdir(parents=True, exist_ok=True)
    DOCS.mkdir(parents=True, exist_ok=True)
    rows = []
    for slug, d, doctype, title, sub, src in PAPERS:
        src = Path(src)
        raw = src.read_text(errors="ignore")
        rows.append({"slug": slug, "date": d, "doc_type": doctype, "title": title,
                     "subtitle": sub or subtitle(raw), "summary": SUMMARY.get(slug) or summary(raw), "source": str(src)})
        if only and slug not in only:
            continue
        s = inline_images(stamp(raw, doctype, d), src.parent)
        folder = OUT / slug
        folder.mkdir(exist_ok=True)
        h, pdf = folder / f"{slug}.html", folder / f"{slug}.pdf"
        h.write_text(s)
        r = subprocess.run(["weasyprint", "-q", str(h), str(pdf)], capture_output=True, text=True)
        print(("ok  " if r.returncode == 0 else "FAIL") + f" {slug}", r.stderr[-300:] if r.returncode else "", flush=True)
        shutil.copy2(h, DOCS / h.name)
        if pdf.exists():
            shutil.copy2(pdf, DOCS / pdf.name)
    rows.sort(key=lambda r: r["date"], reverse=True)
    with open(OUT / "Papers-Summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("wrote", OUT / "Papers-Summary.csv")


if __name__ == "__main__":
    main()
