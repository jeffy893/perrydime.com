#!/usr/bin/env python3
"""
Adds the "Papers" tab to docs/publications.html: the dictated white papers and thought pieces
published by Perry Dime Publications, newest first.

Reads source/publications-prose/papers/Papers-Summary.csv (written by build_papers.py). Each
paper is an expandable card with its summary, a link to read it online and a PDF download.
The files themselves live in docs/assets/papers/.

The tab button and the tab content are wrapped in marker comments, so running this again
replaces them instead of adding a second copy. upsert_publications.py calls it after
regenerating publications.html.
"""
import csv
import html
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent.resolve()
CSV = HERE / "source/publications-prose/papers/Papers-Summary.csv"
PAGE = HERE / "docs/publications.html"
TAB_START, TAB_END = "<!-- papers-tab:start -->", "<!-- papers-tab:end -->"
BODY_START, BODY_END = "<!-- papers:start -->", "<!-- papers:end -->"

STYLE = """<style>
.papers-intro{text-align:center;max-width:640px;margin:0 auto var(--spacing-xl,2rem);color:var(--color-text-muted,#666)}
.papers-list{max-width:820px;margin:0 auto;display:flex;flex-direction:column;gap:.9rem}
.paper{background:#fff;border:1px solid var(--color-secondary-2,#e7e6e1);border-left:4px solid var(--color-accent,#c07b7e);border-radius:10px;box-shadow:0 2px 8px rgba(96,62,41,.06)}
.paper summary{list-style:none;cursor:pointer;padding:1rem 3rem 1rem 1.2rem;position:relative}
.paper summary::-webkit-details-marker{display:none}
.paper summary::after{content:'+';position:absolute;right:1.1rem;top:50%;transform:translateY(-50%);font-size:1.5rem;line-height:1;color:var(--color-primary,#603e29)}
.paper[open] summary::after{content:'\\2212'}
.paper-meta{font:600 .72rem/1.3 system-ui,-apple-system,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:var(--color-accent,#c07b7e);margin:0 0 .3rem}
.paper-title{font-size:1.2rem;line-height:1.3;margin:0;color:var(--color-primary,#603e29)}
.paper-sub{margin:.25rem 0 0;font-style:italic;color:var(--color-text-muted,#666);font-size:.95rem}
.paper-body{padding:0 1.2rem 1.2rem}
.paper-body p{margin:0 0 1rem;line-height:1.6;color:var(--color-text,#2a2a2a)}
.paper-links{display:flex;flex-wrap:wrap;gap:.6rem}
.paper-links a{display:inline-block;padding:.55rem 1rem;border-radius:8px;text-decoration:none;font:600 .9rem system-ui,-apple-system,sans-serif;border:2px solid var(--color-primary,#603e29);color:var(--color-primary,#603e29)}
.paper-links a.pdf{background:var(--color-primary,#603e29);color:#fff}
@media(max-width:640px){.papers-list{padding:0 .4rem}.paper summary{padding:.9rem 2.6rem .9rem 1rem}.paper-title{font-size:1.08rem}.paper-links a{flex:1;text-align:center}}
</style>"""


def esc(s):
    return html.escape(s or "", quote=True)


def long_date(d):
    y, m, dd = map(int, d.split("-"))
    return date(y, m, dd).strftime("%B %-d, %Y")


def card(r):
    slug = r["slug"]
    sub = f'<p class="paper-sub">{esc(r["subtitle"])}</p>' if r["subtitle"] else ""
    return f"""       <details class="paper">
        <summary>
         <p class="paper-meta">{esc(r["doc_type"])} &middot; {long_date(r["date"])}</p>
         <h4 class="paper-title">{esc(r["title"])}</h4>
         {sub}
        </summary>
        <div class="paper-body">
         <p>{esc(r["summary"])}</p>
         <div class="paper-links">
          <a href="assets/papers/{slug}.html" target="_blank" rel="noopener">Read online</a>
          <a class="pdf" href="assets/papers/{slug}.pdf" target="_blank" rel="noopener">Download PDF</a>
         </div>
        </div>
       </details>"""


def strip(s, start, end):
    i = s.find(start)
    if i == -1:
        return s
    j = s.find(end, i) + len(end)
    return s[:i].rstrip(" ") + s[j:].lstrip("\n")


def upsert(page=PAGE):
    rows = sorted(csv.DictReader(open(CSV, encoding="utf-8")), key=lambda r: r["date"], reverse=True)
    s = page.read_text(encoding="utf-8")
    s = strip(strip(s, TAB_START, TAB_END), BODY_START, BODY_END)

    tab = f"""{TAB_START}
      <button class="pub-tab" data-tab="papers">
       <span class="tab-icon">📄</span>
       <span class="tab-label">Papers</span>
       <span class="tab-count">{len(rows)}</span>
      </button>
      {TAB_END}
"""
    body = f"""{BODY_START}
     {STYLE}
     <div class="pub-tab-content" id="papers-content">
      <p class="papers-intro">White papers and thought pieces, dictated by Jefferson Richards and published by Perry Dime Publications. Newest first. Tap a paper to read its summary.</p>
      <div class="papers-list">
{chr(10).join(card(r) for r in rows)}
      </div>
     </div>
     {BODY_END}
"""
    # Tab button goes at the end of the .pub-tabs row.
    i = s.find('<div class="pub-tabs">')
    if i == -1:
        raise SystemExit("pub-tabs not found")
    k = s.find('<div class="pub-tab-content', i)
    j = s.rfind("</div>", i, k)
    s = s[:j] + tab + "     " + s[j:]
    # Tab content goes after the last existing tab content, before the container closes.
    sec = s.find("</section>", s.rfind('class="pub-tab-content'))
    close_container = s.rfind("</div>", 0, sec)
    s = s[:close_container] + body + "    " + s[close_container:]
    page.write_text(s, encoding="utf-8")
    print(f"✓ Papers tab: {len(rows)} papers in {page.name}")


if __name__ == "__main__":
    upsert()
