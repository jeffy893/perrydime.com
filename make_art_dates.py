#!/usr/bin/env python3
"""Write source/art/[<tab>/]_dates.csv (stem,date) so upsert_art.py can sort art newest first.

Dates are "YYYY-MM-DD" or "YYYY-MM-DD HH:MM:SS"; they sort as text. Run this after adding art.

Date for each item, first match wins:
  1. a full date in the original file name (2024-10-27_...),
  2. capture date: EXIF DateTimeOriginal for photos, creation_time for videos,
  3. a year or year-month in the file name (2020_..., 2025-10_...),
  4. the original file's creation date on disk.
Originals: HEIC files in source/art, or the 02_jefferson.cloud files listed in the import scripts.
"""
import csv, json, re, subprocess
from datetime import datetime
from pathlib import Path
from PIL import Image
import pillow_heif
import import_jefferson_cloud_art as art_import
import import_jefferson_cloud_videos as video_import

pillow_heif.register_heif_opener()
HERE = Path(__file__).parent.resolve()
ART = HERE / "source/art"


def name_date(text, full_only):
    m = re.search(r"(20\d\d)[-_](\d\d)[-_](\d\d)", text)
    if m:
        return "-".join(m.groups())
    if full_only:
        return None
    m = re.search(r"(20\d\d)[-_](\d\d)(?!\d)", text)
    if m:
        return f"{m.group(1)}-{m.group(2)}-01"
    m = re.search(r"(?:^|/)(20\d\d)(?:[-_]|$)", text)
    return f"{m.group(1)}-01-01" if m else None


def capture_date(p: Path):
    try:
        if p.suffix.lower() in (".mp4", ".mov", ".m4v"):
            out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=creation_time",
                                  "-of", "json", str(p)], capture_output=True, text=True).stdout
            t = json.loads(out).get("format", {}).get("tags", {}).get("creation_time")
            return t[:19].replace("T", " ") if t else None
        ex = Image.open(p).getexif()
        t = ex.get_ifd(0x8769).get(36867) or ex.get(306)
        return t[:10].replace(":", "-") + t[10:19] if t else None
    except Exception:
        return None


def disk_date(p: Path):
    st = p.stat()
    return datetime.fromtimestamp(getattr(st, "st_birthtime", st.st_mtime)).strftime("%Y-%m-%d %H:%M:%S")


def date_for(p: Path):
    full = name_date(p.name, True) or capture_date(p)
    if full:
        return full
    rough, disk = name_date(str(p), False), disk_date(p)
    # A bare year or year-month in the name is coarse; prefer the file date when it agrees
    if not rough:
        return disk
    known = rough[:4] if rough.endswith("-01-01") else rough[:7]  # year, or year-month
    return disk if disk.startswith(known) else rough


def write(folder: Path, rows):
    with open(folder / "_dates.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["stem", "date"])
        w.writerows(sorted(rows))
    print(f"{folder.relative_to(HERE)}/_dates.csv  {len(rows)} items")


def main():
    # Tabs made from 02_jefferson.cloud
    by_folder = {}
    for folder, rel, name in art_import.ITEMS:
        by_folder.setdefault(folder, []).append((name, date_for(art_import.SRC / rel)))
    for rel, name in video_import.VIDEOS:
        by_folder.setdefault("Videos", []).append((name, date_for(video_import.SRC / rel)))
    for folder, rows in by_folder.items():
        write(ART / folder, rows)
    # Root (General Collection) and other folders: originals live in source/art
    exts = (".heic", ".png", ".jpg", ".jpeg", ".webp")
    write(ART, [(p.stem, date_for(p)) for p in ART.iterdir() if p.is_file() and p.suffix.lower() in exts])
    for d in ART.iterdir():
        if d.is_dir() and d.name not in by_folder:
            rows = [(p.stem, date_for(p)) for p in d.iterdir() if p.is_file() and p.suffix.lower() in exts]
            if rows:
                write(d, rows)


if __name__ == "__main__":
    main()
