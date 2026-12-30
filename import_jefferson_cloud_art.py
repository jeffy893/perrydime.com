#!/usr/bin/env python3
"""Copy poem and idea images from 02_jefferson.cloud into source/art/ tabs, resized for the web.

Each entry maps a file in 02_jefferson.cloud to a tab folder and a display name (the gallery
title comes from the file name). Large images are saved as JPEG, at most 1800 px on the long
side; small PNGs are copied as they are. Run upsert_art.py afterwards to rebuild art.html.
"""
from pathlib import Path
import shutil
from PIL import Image

SRC = Path("/Users/jefferson/02_jefferson.cloud")
ART = Path(__file__).parent.resolve() / "source/art"
MAX = 1800

POETRY = "Poetry_Art"
IDEAS = "Thought_Pieces"
RF = "Responsibility_Futures"

ITEMS = [
    # Poetry
    (POETRY, "02_Poetry/2024-06-23_Modern_Noble_Lie_Poem_JFR.png", "The-Modern-Noble-Lie"),
    (POETRY, "02_Poetry/2024-07-03_Until-thy-labor-poem-jfr.png", "Until-Thy-Labor"),
    (POETRY, "02_Poetry/2024-10-27_Your_absence_is_Treasured.png", "Your-Absence-Is-Treasured"),
    (POETRY, "02_Poetry/2024-12-06_JFR_Prayer.png", "Gratias-Tibi-Ago"),
    (POETRY, "02_Poetry/2024-12-14_JFR_Command.png", "Thou-Mayest-Not-Be-a-Slave"),
    (POETRY, "07_Jefferson_NIL-Marketing/2025-10_New/jefferson-prayer.png", "The-Prayer-of-Jefferson"),
    (POETRY, "11_freedom-to-model/Family_Book_Shelf.png", "Family-Book-Shelf"),
    (POETRY, "11_freedom-to-model/grace-emulsifies.png", "Grace-Emulsifies"),
    (POETRY, "11_freedom-to-model/heretical-fidelian.png", "The-Fid-Alien"),
    (POETRY, "zzz_archive/faith.png", "Faith"),
    (POETRY, "zzz_archive/11_social-media-images/2026-07-04_Lindys-Usherance.png", "Lindys-Usherance"),
    (POETRY, "zzz_archive/11_social-media-images/Drink-from-Time.png", "Drink-from-Time"),
    (POETRY, "zzz_archive/11_social-media-images/all-souls-day.png", "All-Souls-Day"),
    (POETRY, "zzz_archive/11_social-media-images/discovery.png", "Discovery"),
    (POETRY, "zzz_archive/11_social-media-images/first-glance-glow.png", "First-Glance-Glow"),
    (POETRY, "zzz_archive/11_social-media-images/human-in-the-loop.png", "Human-in-the-Loop"),
    (POETRY, "zzz_archive/11_social-media-images/jah-rain.png", "Jah-Rain"),
    (POETRY, "zzz_archive/11_social-media-images/levers-poem.png", "Levers"),
    (POETRY, "zzz_archive/11_social-media-images/masquerade-suspicion.png", "Masquerade-Suspicion"),
    (POETRY, "zzz_archive/11_social-media-images/on-morale.png", "On-Morale"),
    (POETRY, "zzz_archive/11_social-media-images/spot-it.png", "Spot-It"),
    (POETRY, "zzz_archive/11_social-media-images/the-wrestle-complete.png", "The-Narrow-Path-of-the-Wrestle"),
    # Thought pieces, instructions and ideas
    (IDEAS, "03_Event-Horizon/reconciliation/2026_reconciliation.png", "Reconciling-the-Years-Pie"),
    (IDEAS, "06_rhizomatic-art/jefferson-cloud-rhizomatic.png", "The-Jefferson-Cloud"),
    (IDEAS, "07_Jefferson_NIL-Marketing/energy-momentum.png", "Energy-Momentum"),
    (IDEAS, "11_freedom-to-model/2024-10-05_Resource_Magnanimity_Cycle.png", "Resource-Magnanimity-Cycle"),
    (IDEAS, "11_freedom-to-model/Authentic_Relating.png", "Authentic-Relating"),
    (IDEAS, "11_freedom-to-model/CapitlSocialScope.png", "Capital-Social-Scope"),
    (IDEAS, "11_freedom-to-model/Lagrangian_Politics.png", "Lagrangian-Politics"),
    (IDEAS, "11_freedom-to-model/cosmic-mind.png", "Cosmic-Mind"),
    (IDEAS, "11_freedom-to-model/dcov.png", "The-Value-Alignment-Imperative"),
    (IDEAS, "11_freedom-to-model/event-code-distinction.png", "Event-Code-Distinction"),
    (IDEAS, "11_freedom-to-model/garage-lab.png", "Garage-Labs"),
    (IDEAS, "11_freedom-to-model/imposter-syndrome.jpg", "Imposter-Syndrome"),
    (IDEAS, "11_freedom-to-model/survitality.png", "Survitality-of-the-Synapse"),
    (IDEAS, "will-to-commit.jpeg", "The-Sprezzatura-of-Showing-Up"),
    (IDEAS, "zzz_archive/09_Constraints_of_AI/2023-10-09_9_Constraints_of_AI.png", "The-9-Commandments-of-AI"),
    (IDEAS, "zzz_archive/11_social-media-images/academia-salt.png", "Anything-Can-Be-Counted"),
    (IDEAS, "zzz_archive/11_social-media-images/candy-for-your-soul_1.jpg", "Candy-for-Your-Soul-1"),
    (IDEAS, "zzz_archive/11_social-media-images/candy-for-your-soul_2.jpg", "Candy-for-Your-Soul-2"),
    (IDEAS, "zzz_archive/11_social-media-images/candy-for-your-soul_3.jpg", "Candy-for-Your-Soul-3"),
    (IDEAS, "zzz_archive/11_social-media-images/candy-for-your-soul_4.jpg", "Candy-for-Your-Soul-4"),
    (IDEAS, "zzz_archive/11_social-media-images/candy-for-your-soul_5.jpg", "Candy-for-Your-Soul-5"),
    (IDEAS, "zzz_archive/11_social-media-images/helical-commons.png", "The-Helical-Cycle-of-the-Commons"),
    (IDEAS, "zzz_archive/11_social-media-images/liminal-migration.png", "Liminal-Migration"),
    (IDEAS, "zzz_archive/11_social-media-images/prudent-faith.png", "Prudent-Framing-of-What-Will-Have-Been"),
    (IDEAS, "zzz_archive/11_social-media-images/sator-square.jpeg", "Sator-Square"),
    (IDEAS, "zzz_archive/11_social-media-images/senseCentsScents.png", "Sense-Cents-Scents"),
    (IDEAS, "zzz_archive/11_social-media-images/the-good-final.png", "How-to-Align-with-the-Good"),
    (IDEAS, "zzz_archive/11_social-media-images/transition.png", "How-I-Climbed-Out-with-a-Spreadsheet"),
    (IDEAS, "zzz_archive/11_social-media-images/tucson-classes.png", "Tucsons-Social-Classes"),
]
RF_DIR = "11_freedom-to-model/resp-futures-campaign/"
for f, name in [
    ("00_solidarity-hedge.png", "00-Solidarity-Hedge"), ("01_Crypto-Mine.png", "01-Crypto-Mine"),
    ("02_The-Traveling-Analyst.png", "02-The-Traveling-Analyst"), ("03_The-Estranged-Mouse.png", "03-The-Estranged-Mouse"),
    ("04_Pimper.png", "04-Pimper"), ("05_The-Boxers-Strategy.png", "05-The-Boxers-Strategy"),
    ("06_Flo-Gave-me-a-call.png", "06-Flo-Gave-Me-a-Call"), ("07_the-big-sorority-shirt.png", "07-The-Big-Sorority-Shirt"),
    ("08_quotas-took-our-jobs.png", "08-Quotas-Took-Our-Jobs"), ("09_the-brazen-cup.png", "09-The-Brazen-Cup"),
    ("10_The-Re-Porter-Potty.png", "10-The-Re-Porter-Potty"), ("11_the-great-polished-catamaran.png", "11-The-Great-Polished-Catamaran"),
    ("12_Digital-Icarus.png", "12-Digital-Icarus"), ("13_15-minutes-of-fame.png", "13-Fifteen-Minutes-of-Fame"),
    ("14_Lavender-Water.png", "14-Lavender-Water"), ("15_The-Grand-Arbiter.png", "15-The-Grand-Arbiter"),
    ("16_match-your-pretty-eyes.png", "16-To-Match-Your-Pretty-Eyes"), ("17_tactile-education.png", "17-Tactile-Education"),
    ("18_Hermes.png", "18-Hermes"), ("19_Caveman-Fashion.png", "19-Caveman-Fashion"),
    ("cigar-whiskey.png", "20-Cigar-and-Whiskey"), ("private-gardens.png", "21-Private-Gardens"),
    ("social-fractals.png", "22-Social-Fractals"), ("the-oracle-teacher.png", "23-The-Oracle-Teacher"),
]:
    ITEMS.append((RF, RF_DIR + f, name))

DESCRIPTIONS = {
    POETRY: "Poems by Jefferson Richards, set as images for sharing, 2024 to 2026.",
    IDEAS: "Instructions, diagrams and idea cards: thought pieces in picture form, some drawn by hand and some made with AI.",
    RF: "An AI-illustrated campaign for Responsibility Futures. Each scene is a short parable about R = I / N, responsibility as intention over negligence.",
}


def main():
    for folder, rel, name in ITEMS:
        src = SRC / rel
        out_dir = ART / folder
        out_dir.mkdir(parents=True, exist_ok=True)
        im = Image.open(src)
        big = max(im.size) > MAX or src.stat().st_size > 900_000
        if big or src.suffix.lower() not in (".png", ".jpg", ".jpeg"):
            im = im.convert("RGB")
            im.thumbnail((MAX, MAX))
            dest = out_dir / f"{name}.jpg"
            im.save(dest, "JPEG", quality=86, optimize=True, progressive=True)
        else:
            ext = ".jpg" if src.suffix.lower() in (".jpg", ".jpeg") else ".png"
            dest = out_dir / f"{name}{ext}"
            shutil.copy2(src, dest)
        print(f"{folder}/{dest.name}  {dest.stat().st_size // 1024}K")
    for folder, text in DESCRIPTIONS.items():
        (ART / folder / "_description.md").write_text(text + "\n")


if __name__ == "__main__":
    main()
