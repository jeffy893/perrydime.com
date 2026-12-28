#!/usr/bin/env python3.10
"""
Music Page Upsert Script for Perry Dime Website
Reads SoundCloud embeds from source/productions subfolders and melotations PDFs
Generates music.html with Optionality Album, Proofs of Concept, and Melotations tabs
"""

import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from bs4 import BeautifulSoup

# Configuration
SCRIPT_DIR = Path(__file__).parent.resolve()
PRODUCTIONS_DIR = SCRIPT_DIR / "source/productions"
MELOTATIONS_SOURCE = SCRIPT_DIR / "source/productions-melotations"
MELOTATIONS_PDF_TITLE = "Melotations worked out by ear with a Melodica from memory"
MELOTATIONS_DEST = SCRIPT_DIR / "docs/assets/pdfs/melotations"
AUDIO_DEST_ROOT = SCRIPT_DIR / "docs/assets/audio"
OUTPUT_FILE = SCRIPT_DIR / "docs/music.html"
TEMPLATE_FILE = SCRIPT_DIR / "docs/index.html"

# Tab configuration: (subfolder_name, tab_id, tab_label, tab_icon, html_filename_pattern)
TRACK_TABS = [
    ("Optionality Album", "optionality-album", "Optionality Album", "💿", "List-of-SoundCloud-Embed_Optionality.html"),
    ("Proofs of Concept", "proofs-of-concept", "Proofs of Concept", "🎵", "List-of-SoundCloud-Embed_Proofs.html"),
]

# Tabs built from local MP3 files: (subfolder_name, tab_id, tab_label, tab_icon)
# Files are named "NN_Artist_Track-Name.mp3": NN sets the order, and the text after
# "Artist_" (dashes replaced with spaces) is the displayed title.
AUDIO_TABS = [
    ("Christmas", "christmas", "Christmas", "🎄"),
    ("National Anthem", "national-anthem", "National Anthem", "🇺🇸"),
]

# Optional intro block shown above a tab's grid (kept here so regeneration preserves it)
ALBUM_DESCRIPTIONS = {
    "optionality-album": """                    <div class="album-description" style="max-width: 760px; margin: 0 auto 2.5rem; padding: 1.75rem 2rem; border-left: 4px solid var(--accent-color, #ff5500); background: rgba(255, 85, 0, 0.04); border-radius: 0 8px 8px 0;">
                        <p style="margin: 0 0 0.35rem; font-size: 0.85rem; letter-spacing: 0.08em; text-transform: uppercase; opacity: 0.7;">Jan 2021 – Mar 2026</p>
                        <h3 style="margin: 0 0 0.75rem; font-size: 1.4rem;">Optionality: An Experimental Album</h3>
                        <p style="margin: 0 0 1rem; font-style: italic; opacity: 0.85;">An honest depiction of the Optionality differential and resultant adaptation with Usury.</p>
                        <p style="margin: 0; line-height: 1.7;">A four-year journey bridging written poetry and musical composition. Prototyped tracks with MIDI, Ableton, and vocal arrangements, then validated via SoundCloud engagement data. Used Zipf's Law distribution in listener behavior to select the top 11 tracks. Nested the lead track in raw form at the axis point while leveraging Suno AI for production—exploring human intent meets generative technology. With a kicker leaning into Uncle YahYoKah's grace.</p>
                    </div>""",
}


def load_audio_tabs():
    """Copy local MP3s to docs/assets/audio/<tab_id>/ and build tab data."""
    tabs = []
    for subfolder_name, tab_id, tab_label, tab_icon in AUDIO_TABS:
        src_dir = PRODUCTIONS_DIR / subfolder_name
        if not src_dir.exists():
            print(f"  Warning: {src_dir} not found, skipping")
            continue
        dest_dir = AUDIO_DEST_ROOT / tab_id
        dest_dir.mkdir(parents=True, exist_ok=True)
        tracks = []
        for mp3 in sorted(src_dir.glob("[0-9][0-9]_*.mp3")):
            dest = dest_dir / mp3.name
            if not dest.exists() or dest.stat().st_size != mp3.stat().st_size:
                shutil.copy2(mp3, dest)
                print(f"  ✓ Copied: {mp3.name}")
            parts = mp3.stem.split('_', 2)
            number = parts[0]
            title = (parts[2] if len(parts) == 3 else parts[-1]).replace('-', ' ')
            tracks.append({
                'id': f"{tab_id}-{number}",
                'title': title,
                'full_embed': (
                    f'<audio controls preload="none">'
                    f'<source src="assets/audio/{tab_id}/{mp3.name}" type="audio/mpeg"/>'
                    f'Your browser does not support audio playback.</audio>'
                ),
            })
        print(f"  Found {len(tracks)} tracks in {subfolder_name}")
        tabs.append({'tab_id': tab_id, 'tab_label': tab_label, 'tab_icon': tab_icon, 'tracks': tracks})
    return tabs


def extract_score_pages(pdf_file):
    """Pull each scanned page out of a melotations PDF as a JPEG for the
    in-page score viewer (docs/assets/js/score-viewer.js).

    Writes <pdf-stem>/page-01.jpg, page-02.jpg, ... next to the PDF. The JPEG
    data is copied out of the PDF as-is (pdfimages -j), so nothing is
    recompressed. Needs poppler's pdfimages and pdfinfo. Returns the page
    count, or 0 if the pages could not be extracted (the page then falls back
    to embedding the PDF).
    """
    out_dir = pdf_file.parent / pdf_file.stem
    existing = sorted(out_dir.glob("page-*.jpg"))
    if existing and all(f.stat().st_mtime >= pdf_file.stat().st_mtime for f in existing):
        return len(existing)
    if not (shutil.which("pdfimages") and shutil.which("pdfinfo")):
        print(f"  ! pdfimages/pdfinfo not found; {pdf_file.name} will be embedded as a PDF")
        return len(existing)
    info = subprocess.run(["pdfinfo", str(pdf_file)], capture_output=True, text=True, check=True).stdout
    pages = int(re.search(r"^Pages:\s+(\d+)", info, re.M).group(1))
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdfimages", "-j", str(pdf_file), f"{tmp}/p"], check=True)
        jpgs = sorted(Path(tmp).glob("p-*.jpg"))
        others = [f for f in Path(tmp).glob("p-*") if f.suffix != ".jpg"]
        if len(jpgs) != pages or others:
            print(f"  ! {pdf_file.name}: expected one JPEG scan per page; embedding as a PDF instead")
            return 0
        if out_dir.exists():
            shutil.rmtree(out_dir)
        out_dir.mkdir(parents=True)
        for i, f in enumerate(jpgs, 1):
            shutil.copy2(f, out_dir / f"page-{i:02d}.jpg")
    print(f"  ✓ Extracted {pages} score pages: {out_dir.relative_to(SCRIPT_DIR)}")
    return pages


def melotation_pdf_html(melotation):
    """In-page score viewer for a melotations PDF, or an embedded PDF if its
    pages could not be extracted."""
    path, pages = melotation['path'], melotation.get('pages', 0)
    link = f'''<p class="melotation-pdf-link"><a href="{path}" target="_blank" class="melotation-link">Open the PDF in a new tab</a></p>'''
    if not pages:
        return f'''                <div class="melotation-pdf">
                    <h4>{MELOTATIONS_PDF_TITLE}</h4>
                    <iframe class="melotation-pdf-frame" src="{path}#view=FitH" title="{MELOTATIONS_PDF_TITLE} (PDF)" loading="lazy" style="width:100%;height:85vh;min-height:480px;border:0"></iframe>
                    {link}
                </div>'''
    base = f"{melotation['pages_dir']}/page-"
    chev = lambda d: f'<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" d="{d}"/></svg>'
    full = '<svg viewBox="0 0 16 16" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="1.8" d="M1 6V1h5M10 1h5v5M15 10v5h-5M6 15H1v-5"/></svg>'
    return f'''                <div class="melotation-pdf">
                    <h4>{MELOTATIONS_PDF_TITLE}</h4>
                    <div class="score-viewer" data-base="{base}" data-pages="{pages}" data-title="{MELOTATIONS_PDF_TITLE}">
                        <div class="sv-stage"><img class="sv-page" src="{base}01.jpg" alt="{MELOTATIONS_PDF_TITLE}, page 1 of {pages}" width="1700" height="2210" loading="lazy" decoding="async"></div>
                        <div class="sv-bar">
                            <button type="button" class="sv-prev" aria-label="Previous page">{chev("M15 4l-8 8 8 8")}</button>
                            <label class="sv-count">Page <select class="sv-jump" aria-label="Go to page"></select> of {pages}</label>
                            <button type="button" class="sv-next" aria-label="Next page">{chev("M9 4l8 8-8 8")}</button>
                            <button type="button" class="sv-zoom" aria-label="Zoom">Fit page</button>
                            <button type="button" class="sv-full" aria-label="Full screen" title="Full screen">{full}</button>
                        </div>
                    </div>
                    {link}
                </div>
                <script src="assets/js/score-viewer.js" defer></script>'''


def copy_melotations():
    """Copy melotation PDFs from source to docs"""
    if not MELOTATIONS_SOURCE.exists():
        print(f"Warning: {MELOTATIONS_SOURCE} does not exist")
        return []

    MELOTATIONS_DEST.mkdir(parents=True, exist_ok=True)

    copied_count = 0
    skipped_count = 0
    melotations = []

    for pdf_file in sorted(MELOTATIONS_SOURCE.glob("*.pdf")):
        dest_file = MELOTATIONS_DEST / pdf_file.name
        title = pdf_file.stem
        title = re.sub(r'^\d{4}-\d{2}-\d{2}_', '', title)
        title = title.replace('_', ' ').replace('-', ' ')

        if not dest_file.exists():
            shutil.copy2(pdf_file, dest_file)
            print(f"  ✓ Copied: {pdf_file.name}")
            copied_count += 1
        else:
            skipped_count += 1

        melotations.append({
            'filename': pdf_file.name,
            'title': title,
            'path': f"assets/pdfs/melotations/{pdf_file.name}",
            'pages_dir': f"assets/pdfs/melotations/{dest_file.stem}",
            'pages': extract_score_pages(dest_file),
        })

    print(f"\n  Melotations copied: {copied_count}")
    print(f"  Melotations skipped (already exist): {skipped_count}")
    return melotations


def extract_track_info(embed_html):
    """Extract track information from SoundCloud embed HTML."""
    tracks = []
    iframes = re.findall(r'<iframe[^>]*src="([^"]*)"[^>]*></iframe>', embed_html)
    titles = re.findall(r'title="([^"]*)"[^>]*style="color: #cccccc; text-decoration: none;">([^<]*)</a></div>', embed_html)

    for i, iframe_src in enumerate(iframes):
        track_id_match = re.search(r'tracks%253A(\d+)', iframe_src)
        if track_id_match:
            track_id = track_id_match.group(1)
            title = "Unknown Track"
            if i < len(titles):
                title = titles[i][1] if len(titles[i]) > 1 else titles[i][0]
            tracks.append({
                'id': track_id,
                'title': title,
                'embed_src': iframe_src,
                'full_embed': f'<iframe width="100%" height="300" scrolling="no" frameborder="no" allow="autoplay" src="{iframe_src}"></iframe>'
            })
    return tracks


def load_tracks_from_subfolders():
    """Load tracks from each subfolder in source/productions."""
    all_tabs = []
    for subfolder_name, tab_id, tab_label, tab_icon, html_filename in TRACK_TABS:
        source_file = PRODUCTIONS_DIR / subfolder_name / html_filename
        if not source_file.exists():
            print(f"  Warning: {source_file} not found, skipping")
            continue
        with open(source_file, 'r', encoding='utf-8') as f:
            source_html = f.read()
        tracks = extract_track_info(source_html)
        print(f"  Found {len(tracks)} tracks in {subfolder_name}")
        all_tabs.append({
            'tab_id': tab_id,
            'tab_label': tab_label,
            'tab_icon': tab_icon,
            'tracks': tracks,
        })
    return all_tabs


# Melotations shown as on-page sheet music (SVG) with a playable MP3, generated
# by build_soul_beat.py: (folder name, title, description)
SCORE_MELOTATIONS = [
    ("soul-beat", "Soul Beat", "The beat that has rested in my soul throughout my life. It comes out when I drum my hands on my chest, in bed or at my desk, while being skooled."),
    ("shareholder-son", "Shareholder Son", "In a dream, I swam past the lesser gods in a spaceship to dock Zeus at the port of a goddess. While he courted, he asked me to take the helm."),
    ("artificial-intercourse", "Artificial_Intercourse", "Guitar music from the Survitality book."),
    ("buried-intercourse", "Buried_Intercourse", "Guitar music from the Survitality book, recomposed from my 2022 recording of the piece, including its slow chordal intro."),
    ("natural-intercourse", "Natural_Intercourse", "Guitar music from the Survitality book, inspired by Led Zeppelin's \"Since I've Been Loving You.\""),
    ("godfather-theme", "Godfather Theme", "The Love Theme from The Godfather by Nino Rota, played by ear for years, notated from that recording."),
]
SCORE_ASSET_DIR = "assets/melotations"
DEFAULT_HINT = "Press play to hear it rendered from the notation."
# Cards whose audio is a real recording, not rendered from the notation
SCORE_HINTS = {
    "shareholder-son": "Press play to hear the original recording.",
    "godfather-theme": "Press play to hear the original recording.",
}


def build_score_cards():
    """Cards that display sheet music inline with an audio player."""
    cards = []
    for folder, title, description in SCORE_MELOTATIONS:
        base = SCRIPT_DIR / "docs" / SCORE_ASSET_DIR / folder
        svg, mp3 = base / f"{folder}.svg", base / f"{folder}.mp3"
        if not (svg.exists() and mp3.exists()):
            print(f"  Warning: score assets missing for {folder}, run build_soul_beat.py")
            continue
        cards.append(
            f'''                <div class="melotation-score">
                    <h4>{title}</h4>
                    <p>{description}</p>
                    <img src="{SCORE_ASSET_DIR}/{folder}/{folder}.svg" alt="Sheet music for {title}" loading="lazy"/>
                    <p class="melotation-score-hint">{SCORE_HINTS.get(folder, DEFAULT_HINT)}</p>
                    <audio controls="" preload="none">
                        <source src="{SCORE_ASSET_DIR}/{folder}/{folder}.mp3" type="audio/mpeg"/>
                        Your browser does not support audio playback.
                    </audio>
                </div>''')
    return '\n'.join(cards)


def create_music_page(track_tabs, melotations, template_file, output_file):
    """Create or update the music.html page with tabs."""
    with open(template_file, 'r', encoding='utf-8') as f:
        template = f.read()

    soup = BeautifulSoup(template, 'html.parser')

    # Update title
    title_tag = soup.find('title')
    if title_tag:
        title_tag.string = "Music | Perry Dime"

    # Update active nav link
    nav_links = soup.find_all('a', href=True)
    for link in nav_links:
        if 'index.html' in link.get('href', ''):
            classes = link.get('class', [])
            if 'active' in classes:
                classes.remove('active')
            link['class'] = classes
        if 'music.html' in link.get('href', ''):
            classes = link.get('class', [])
            if 'active' not in classes:
                classes.append('active')
            link['class'] = classes

    main_tag = soup.find('main')
    if main_tag:
        # Build tab buttons HTML
        tab_buttons = []
        tab_contents = []
        first = True
        for tab in track_tabs:
            active_class = ' active' if first else ''
            tab_buttons.append(
                f'''                    <button class="music-tab{active_class}" data-tab="{tab['tab_id']}">
                        <span class="tab-icon">{tab['tab_icon']}</span>
                        <span class="tab-label">{tab['tab_label']}</span>
                        <span class="tab-count">{len(tab['tracks'])}</span>
                    </button>'''
            )
            tracks_embeds = '\n'.join([
                f'''                <div class="music-item" data-track-id="{track['id']}">
                    {track['full_embed']}
                    <div class="music-info">
                        <h3>{track['title']}</h3>
                    </div>
                </div>''' for track in tab['tracks']
            ])
            tab_contents.append(
                f'''                <div class="music-tab-content{active_class}" id="{tab['tab_id']}-content">
{ALBUM_DESCRIPTIONS.get(tab['tab_id'], '')}
                    <div class="music-grid">
{tracks_embeds}
                    </div><!-- end music-grid -->
                </div>'''
            )
            first = False

        # Melotations tab button
        tab_buttons.append(
            f'''                    <button class="music-tab" data-tab="melotations">
                        <span class="tab-icon">🎼</span>
                        <span class="tab-label">Melotations</span>
                        <span class="tab-count">{len(melotations) + len(SCORE_MELOTATIONS)}</span>
                    </button>'''
        )

        # Melotations tab content
        melotations_embeds = '\n'.join(melotation_pdf_html(m) for m in melotations)
        score_cards = build_score_cards()
        tab_contents.append(
            f'''                <div class="music-tab-content" id="melotations-content">
{score_cards}
{melotations_embeds}
                </div>'''
        )
        tab_buttons_html = '\n'.join(tab_buttons)
        tab_contents_html = '\n'.join(tab_contents)

        total_tracks = sum(len(t['tracks']) for t in track_tabs)

        new_main = f'''
        <!-- Hero Section -->
        <section class="hero">
            <div class="hero-content">
                <h2>Music</h2>
                <p class="lead">Musical compositions and sonic explorations by Perry Dime.</p>
            </div>
        </section>

        <!-- Music Section with Tabs -->
        <section class="music-section">
            <div class="container">
                <h2>Musical Works</h2>
                <p class="section-intro">Listen to original tracks and explore musical notation.</p>
                
                <!-- Tab Navigation -->
                <div class="music-tabs">
{tab_buttons_html}
                </div>
                
                <!-- Tab Contents -->
{tab_contents_html}
            </div>
        </section>
'''
        main_tag.clear()
        main_tag.append(BeautifulSoup(new_main, 'html.parser'))

    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(str(soup.prettify()))

    total_tracks = sum(len(t['tracks']) for t in track_tabs)
    return total_tracks, len(melotations)


def main():
    """Main execution."""
    print("=" * 70)
    print("Perry Dime Music Page Upsert")
    print("=" * 70)
    print()

    # Copy melotations PDFs
    print("1. Copying melotations PDFs from source...")
    melotations = copy_melotations()
    print(f"Found {len(melotations)} melotations")

    # Load tracks from subfolders
    print(f"\n2. Reading SoundCloud embeds from subfolders in: {PRODUCTIONS_DIR}")
    track_tabs = load_tracks_from_subfolders()
    print("\n   Reading local MP3 albums...")
    track_tabs += load_audio_tabs()

    if not track_tabs:
        print("No track tabs found!")
        return

    # Display tracks per tab
    for tab in track_tabs:
        print(f"\n  {tab['tab_label']}:")
        for i, track in enumerate(tab['tracks'], 1):
            print(f"    {i}. {track['title']} (ID: {track['id']})")

    if melotations:
        print("\n  Melotations:")
        for i, m in enumerate(melotations, 1):
            print(f"    {i}. {m['title']}")

    # Create music page
    print(f"\n3. Generating music page: {OUTPUT_FILE}")
    tracks_count, melotations_count = create_music_page(track_tabs, melotations, TEMPLATE_FILE, OUTPUT_FILE)

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total tracks: {tracks_count}")
    print(f"Total melotations: {melotations_count}")
    print(f"Tabs: {', '.join(t['tab_label'] for t in track_tabs)} + Melotations")
    print(f"Output file: {OUTPUT_FILE}")
    print("=" * 70)


if __name__ == "__main__":
    main()
