#!/usr/bin/env python3
"""Compress videos from 02_jefferson.cloud into source/art/Videos/ for the art page.

Each clip is re-encoded to H.264/AAC MP4 at most 1280 px on the long side (CRF 28, 96 kbps audio,
faststart so it streams), and a poster frame is saved to posters/<name>.jpg. Run upsert_art.py
afterwards to rebuild art.html.
"""
import subprocess
from pathlib import Path

SRC = Path("/Users/jefferson/02_jefferson.cloud")
OUT = Path(__file__).parent.resolve() / "source/art/Videos"
N = "07_Jefferson_NIL-Marketing/"

VIDEOS = [
    ("04_MIND/municipal-information-new-deal.mp4", "2026-MIND-Responsibility-Index"),
    (N + "2020_Yuma-Dunes.MOV", "2020-Yuma-Dunes"),
    (N + "2022_Boston-Acquarium.MOV", "2022-Boston-Aquarium"),
    (N + "2024_Drum-Circle.MOV", "2024-Drum-Circle"),
    (N + "2024_Popup-Sk8.MOV", "2024-Popup-Sk8"),
    (N + "2024_Ren-Fair.MOV", "2024-Ren-Fair"),
    (N + "2024_Tucson-Roadrunners.MOV", "2024-Tucson-Roadrunners"),
    (N + "2025-09-13_football.mp4", "2025-Football"),
    (N + "2025-09-30_La-Donna-Mobile.mp4", "2025-La-Donna-Mobile"),
    (N + "2025-10_New/canada-beaker.mp4", "2025-Canada-Beaker"),
    (N + "2026-09-11_Short-Campaign/IMG_4701.MOV", "2026-Ballpark"),
    (N + "2026-09-11_Short-Campaign/IMG_4707.MOV", "2026-Japanese-Garden"),
    (N + "2026-09-11_Short-Campaign/IMG_4711.MOV", "2026-Garden-Waterfall"),
    (N + "bills-acres.MOV", "Bills-Acres"),
    (N + "ky-cuz.MOV", "KY-Cuz"),
    (N + "manhattan-fireworks.MOV", "Manhattan-Fireworks"),
    (N + "nathans-hotdogs.MOV", "Nathans-Hotdogs"),
    ("zzz_archive/halloween.MOV", "Halloween"),
    ("zzz_archive/mustache-no-audio.mp4", "Mustache"),
]

# Clips with busy motion (foliage) that stay large at the defaults: (max size, CRF)
HARD = {"Bills-Acres": (960, 33)}

DESCRIPTION = "Short clips: an explainer for the Municipal Information New Deal, and moments from the road, 2020 to 2026."


def run(cmd):
    subprocess.run(cmd, check=True, stdin=subprocess.DEVNULL)


def main():
    (OUT / "posters").mkdir(parents=True, exist_ok=True)
    for rel, name in VIDEOS:
        src, mp4, jpg = SRC / rel, OUT / f"{name}.mp4", OUT / "posters" / f"{name}.jpg"
        size, crf = HARD.get(name, (1280, 28))
        if not mp4.exists():
            run(["ffmpeg", "-v", "error", "-y", "-i", str(src),
                 "-vf", f"scale='if(gt(iw,ih),min({size},iw),-2)':'if(gt(iw,ih),-2,min({size},ih))',fps=30",
                 "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p",
                 "-c:a", "aac", "-b:a", "96k", "-ac", "2", "-movflags", "+faststart", str(mp4)])
        if not jpg.exists():
            run(["ffmpeg", "-v", "error", "-y", "-ss", "1", "-i", str(mp4), "-frames:v", "1",
                 "-vf", "scale='if(gt(iw,ih),800,-2)':'if(gt(iw,ih),-2,800)'", "-q:v", "4", str(jpg)])
        print(f"{name}.mp4  {src.stat().st_size // 1024}K -> {mp4.stat().st_size // 1024}K", flush=True)
    (OUT / "_description.md").write_text(DESCRIPTION + "\n")


if __name__ == "__main__":
    main()
