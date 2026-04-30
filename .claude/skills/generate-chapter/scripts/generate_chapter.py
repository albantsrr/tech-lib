#!/usr/bin/env python3
"""
generate_chapter.py — Brainer chapter restitution helper.

Two modes:
  1. Prepare: clean XHTML, embed image URLs
     Usage: python generate_chapter.py <book-slug> <chapter-number> <xhtml-path>

  2. Push: read temp output HTML and publish via API
     Usage: python generate_chapter.py <book-slug> <chapter-number> --push
"""

import json
import os
import sys
from pathlib import Path

try:
    import requests
except ImportError:
    sys.exit("ERROR: requests library not installed. Run: pip install requests")

try:
    from bs4 import BeautifulSoup
except ImportError:
    sys.exit("ERROR: beautifulsoup4 not installed. Run: pip install beautifulsoup4 lxml")

from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv("API_URL", "http://localhost:8000")
BRAINER_TOKEN = os.getenv("BRAINER_TOKEN", "")
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent.parent
TEMP_DIR = PROJECT_ROOT / "temp"

sys.path.insert(0, str(Path(__file__).parent))
from clean_xhtml import clean_xhtml as _clean_xhtml


def _auth_headers() -> dict:
    if BRAINER_TOKEN:
        return {"Authorization": f"Bearer {BRAINER_TOKEN}"}
    print("⚠️  BRAINER_TOKEN not set — write requests will fail (401).")
    return {}


def check_backend():
    try:
        requests.get(f"{API_URL}/api/books", timeout=2)
        return True
    except requests.exceptions.RequestException as e:
        print(f"\n❌ Backend not accessible at {API_URL}: {e}")
        print(f"   Run: uvicorn api.main:app --reload --host 0.0.0.0\n")
        return False


def get_chapter_info(book_slug: str, chapter_num: int) -> dict | None:
    response = requests.get(f"{API_URL}/api/books/{book_slug}/chapters", timeout=5)
    if response.status_code != 200:
        print(f"❌ Failed to fetch chapters: {response.status_code}")
        return None
    for ch in response.json():
        if ch["order"] == chapter_num:
            return ch
    return None


def find_book_dir(book_slug: str) -> Path | None:
    for book_dir in (PROJECT_ROOT / "books").iterdir():
        if not book_dir.is_dir():
            continue
        source_map = book_dir / "source-map.json"
        if source_map.exists():
            try:
                data = json.loads(source_map.read_text())
                if data.get("book_slug") == book_slug:
                    return book_dir
            except Exception:
                continue
    return None


def find_images_dir(book_dir: Path) -> Path | None:
    candidates = [
        book_dir / "OEBPS" / "Images",
        book_dir / "images" / "OEBPS",
        book_dir / "OEBPS" / "OEBPS" / "Images",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def extract_images(xhtml_path: Path, book_slug: str, images_dir: Path | None) -> list[dict]:
    content = xhtml_path.read_text(encoding="utf-8")
    soup = BeautifulSoup(content, "lxml")

    images = []
    seen = set()

    for img in soup.find_all("img"):
        src = img.get("src", "")
        if not src or src in seen:
            continue
        seen.add(src)

        filename = Path(src).name
        exists = bool(images_dir and list(images_dir.rglob(filename)))

        images.append({
            "original_src": src,
            "filename": filename,
            "exists": exists,
            "api_url": f"/api/images/{book_slug}/{filename}",
        })

    return images


def embed_image_urls(content: str, images: list[dict]) -> str:
    """Replace img src attributes with resolved API URLs directly in the XHTML string."""
    for img_info in images:
        original = img_info["original_src"]
        api_url = img_info["api_url"]
        suffix = ' data-missing="true"' if not img_info["exists"] else ""
        content = content.replace(f'src="{original}"', f'src="{api_url}"{suffix}')
    return content


def update_chapter(book_slug: str, chapter_slug: str, html_content: str) -> bool:
    response = requests.put(
        f"{API_URL}/api/books/{book_slug}/chapters/{chapter_slug}",
        json={"content": html_content},
        headers=_auth_headers(),
        timeout=10,
    )
    if response.status_code == 200:
        print(f"✅ Chapter '{chapter_slug}' updated successfully")
        return True
    print(f"❌ Failed to update chapter: {response.status_code} - {response.text}")
    return False


def prefix(book_slug: str, chapter_num: int) -> str:
    return f"chapter_{book_slug}_ch{chapter_num:02d}"


def cmd_prepare(book_slug: str, chapter_num: int, xhtml_path: Path):
    """Clean XHTML, embed image URLs, write single cleaned file."""
    if not check_backend():
        sys.exit(1)

    chapter = get_chapter_info(book_slug, chapter_num)
    if not chapter:
        print(f"❌ Chapter {chapter_num} not found in book '{book_slug}'")
        sys.exit(1)

    TEMP_DIR.mkdir(exist_ok=True)
    raw_content = xhtml_path.read_text(encoding="utf-8")
    cleaned_content, stats = _clean_xhtml(raw_content)

    cleaned_file = TEMP_DIR / f"{prefix(book_slug, chapter_num)}_cleaned.xhtml"
    cleaned_file.write_text(cleaned_content, encoding="utf-8")

    book_dir = find_book_dir(book_slug)
    images_dir = find_images_dir(book_dir) if book_dir else None
    images = extract_images(cleaned_file, book_slug, images_dir)

    embedded_content = embed_image_urls(cleaned_content, images)
    cleaned_file.write_text(embedded_content, encoding="utf-8")

    missing = sum(1 for img in images if not img["exists"])

    print("=" * 70)
    print("  Brainer — Generate Chapter (Restitution)")
    print("=" * 70)
    print(f"\n  Book slug:    {book_slug}")
    print(f"  Chapter:      {chapter_num} — {chapter['title']}")
    print(f"  Chapter slug: {chapter['slug']}")
    print(f"  XHTML source: {xhtml_path}")
    print(f"\n  Nettoyage XHTML :")
    print(f"    Original : ~{stats['original_tokens']:,} tokens ({stats['original_chars']:,} chars)")
    print(f"    Nettoyé  : ~{stats['cleaned_tokens']:,} tokens ({stats['cleaned_chars']:,} chars)")
    print(f"    Économie : {stats['savings_pct']:.0f}%")
    if stats.get("exercises_removed"):
        print(f"    Exercices supprimés : {stats['exercises_removed']}")
    print(f"\n  Images : {len(images)}", end="")
    if missing:
        print(f" ({missing} manquantes)", end="")
    print(" — URLs embarquées dans le XHTML")
    print(f"\n  Fichier nettoyé → {cleaned_file}")
    print(f"\n  Next: Claude lit le XHTML nettoyé et écrit :")
    print(f"    temp/{prefix(book_slug, chapter_num)}_output.html")
    print()


def cmd_push(book_slug: str, chapter_num: int):
    """Read output HTML from temp/ and push to API."""
    if not check_backend():
        sys.exit(1)

    chapter = get_chapter_info(book_slug, chapter_num)
    if not chapter:
        print(f"❌ Chapter {chapter_num} not found in book '{book_slug}'")
        sys.exit(1)

    output_file = TEMP_DIR / f"{prefix(book_slug, chapter_num)}_output.html"
    if not output_file.exists():
        print(f"❌ Output file not found: {output_file}")
        print(f"   Claude must write the restituted HTML there first.")
        sys.exit(1)

    html_content = output_file.read_text(encoding="utf-8")

    em_dash_count = html_content.count("—")
    if em_dash_count:
        print(f"⚠️  {em_dash_count} tiret(s) cadratin(s) détecté(s) — à corriger dans le HTML")

    if update_chapter(book_slug, chapter["slug"], html_content):
        output_file.unlink()
        cleaned_file = TEMP_DIR / f"{prefix(book_slug, chapter_num)}_cleaned.xhtml"
        if cleaned_file.exists():
            cleaned_file.unlink()
        print("✅ temp/ nettoyé")


def main():
    print("=" * 70)
    print("  Brainer — Generate Chapter")
    print("=" * 70)

    if len(sys.argv) < 3:
        print("\nUsage:")
        print("  python generate_chapter.py <book-slug> <chapter-num> <xhtml-path>  # prepare")
        print("  python generate_chapter.py <book-slug> <chapter-num> --push        # push")
        sys.exit(1)

    book_slug = sys.argv[1]
    try:
        chapter_num = int(sys.argv[2])
    except ValueError:
        sys.exit(f"❌ Chapter number must be an integer, got: {sys.argv[2]}")

    if len(sys.argv) >= 4 and sys.argv[3] == "--push":
        cmd_push(book_slug, chapter_num)
    elif len(sys.argv) >= 4:
        xhtml_path = Path(sys.argv[3])
        if not xhtml_path.exists():
            sys.exit(f"❌ XHTML file not found: {xhtml_path}")
        cmd_prepare(book_slug, chapter_num, xhtml_path)
    else:
        print("❌ Missing argument: provide <xhtml-path> or --push")
        sys.exit(1)


if __name__ == "__main__":
    main()
