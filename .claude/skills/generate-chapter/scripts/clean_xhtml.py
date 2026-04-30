#!/usr/bin/env python3
"""
Clean XHTML files before DeepL translation.

Removes EPUB boilerplate, verbose markup, and exercise blocks,
producing a minimal HTML file that DeepL can translate cleanly.

Usage:
    python scripts/clean_xhtml.py <xhtml-file> [--output <file>] [--in-place]
    python scripts/clean_xhtml.py books/MyBook/OEBPS/ch01.xhtml
    python scripts/clean_xhtml.py books/MyBook/OEBPS/ch01.xhtml --in-place
"""

import re
import sys
import argparse
from pathlib import Path

try:
    from bs4 import BeautifulSoup, NavigableString, Tag
except ImportError:
    sys.exit("ERROR: beautifulsoup4 not installed. Run: pip install beautifulsoup4 lxml")


EXERCISE_KEYWORDS = [
    "practice", "exercise", "exercises", "problem", "problems",
    "answer", "answers", "solution", "solutions", "worked example",
    "try it", "self-check", "checkpoint",
]

# TeX4ht-generated span classes (font/size styling, no semantic value)
TEX_SPAN_CLASSES = re.compile(
    r"^(cm[a-z]+-\d+|ec[a-z]+-\d+|msb[a-z]+-\d+|ptm[a-z]+-\d+|"
    r"math-display|math-inline|left|right|center|frac|align-even|align-odd)$"
)


def _is_exercise_heading(tag: Tag) -> bool:
    text = tag.get_text(strip=True).lower()
    return any(kw in text for kw in EXERCISE_KEYWORDS)


def _heading_level(tag: Tag) -> int:
    """Return heading level (1-6) or 0 if not a heading."""
    if tag.name in ("h1", "h2", "h3", "h4", "h5", "h6"):
        return int(tag.name[1])
    return 0


def _is_heading_like(tag: Tag) -> bool:
    """True for real headings and paragraph-acting-as-heading patterns."""
    if _heading_level(tag) > 0:
        return True
    # TeX4ht pattern: <p><span class="paragraphHead">...</span></p>
    if tag.name == "p":
        spans = tag.find_all("span", recursive=False)
        if spans and any("Head" in (s.get("class", [""])[0] if s.get("class") else "") for s in spans):
            return True
    return False


def remove_exercise_blocks(soup: BeautifulSoup) -> int:
    """Remove exercise/answer sections. Returns number of blocks removed."""
    removed = 0
    body = soup.find("body") or soup

    # Collect all tags in document order
    all_tags = list(body.find_all(True))

    i = 0
    while i < len(all_tags):
        tag = all_tags[i]
        if not tag.parent:  # already removed
            i += 1
            continue

        if _is_heading_like(tag) and _is_exercise_heading(tag):
            level = _heading_level(tag)

            # Collect siblings to remove: this heading + everything until
            # next heading of same or higher level (or end of parent)
            to_remove = []
            current = tag
            while current:
                to_remove.append(current)
                next_sib = current.find_next_sibling()
                if next_sib is None:
                    break
                next_level = _heading_level(next_sib)
                # Stop if we hit a real heading of same/higher level
                if next_level > 0 and (level == 0 or next_level <= level):
                    break
                # Stop if we hit another paragraph-heading (non-exercise)
                if _is_heading_like(next_sib) and not _is_exercise_heading(next_sib):
                    break
                current = next_sib

            for el in to_remove:
                el.decompose()
            removed += 1

        i += 1

    return removed


def unwrap_tex_spans(soup: BeautifulSoup) -> None:
    """Unwrap TeX4ht font-styling spans that add no semantic value."""
    for span in soup.find_all("span"):
        classes = span.get("class", [])
        if not classes:
            # Span with no class and no other attributes — unwrap
            if not span.attrs:
                span.unwrap()
        elif all(TEX_SPAN_CLASSES.match(c) for c in classes):
            span.unwrap()


def remove_page_anchors(soup: BeautifulSoup) -> None:
    """Remove empty anchor tags used as page markers: <a id="page_N"></a>."""
    for a in soup.find_all("a"):
        href = a.get("href", "")
        a_id = a.get("id", "")
        text = a.get_text(strip=True)
        # Page marker: no href (or href="#"), has id, no visible content
        if not href and a_id and not text and not a.find_all(True):
            a.decompose()
        # Internal-only anchor with no text
        elif href.startswith("#") and not text and not a.find_all(True):
            a.decompose()


def strip_attributes(tag: Tag) -> None:
    """Remove all non-essential attributes from a tag."""
    keep_attrs = set()

    if tag.name == "img":
        keep_attrs = {"src", "alt"}
    elif tag.name == "figure":
        keep_attrs = set()  # id removed too; API URLs are in images.json
    elif tag.name == "a":
        keep_attrs = {"href"}
    elif tag.name == "code":
        # Keep class only for language-* hints
        classes = tag.get("class", [])
        if any(c.startswith("language-") for c in classes):
            keep_attrs = {"class"}
    elif tag.name in ("td", "th"):
        keep_attrs = {"colspan", "rowspan"}

    # Remove all attrs not in keep list
    for attr in list(tag.attrs.keys()):
        if attr not in keep_attrs:
            del tag.attrs[attr]

    # For code: clean class to only language-* values
    if tag.name == "code" and "class" in tag.attrs:
        lang_classes = [c for c in tag["class"] if c.startswith("language-")]
        if lang_classes:
            tag["class"] = lang_classes
        else:
            del tag["class"]


def clean_xhtml(content: str) -> tuple[str, dict]:
    """Clean XHTML content. Returns (cleaned_html, stats)."""
    original_len = len(content)

    soup = BeautifulSoup(content, "lxml")

    # Extract body only
    body = soup.find("body")
    if not body:
        body = soup

    # Remove footnote sections
    for sel in ["div.footnotes", "section.footnotes", "aside.footnotes",
                "div[class*='footnote']", "ol.footnotes"]:
        for el in soup.select(sel):
            el.decompose()

    # Remove exercise blocks (before attribute stripping for better detection)
    exercises_removed = remove_exercise_blocks(soup)

    # Remove page anchors
    remove_page_anchors(soup)

    # Unwrap TeX4ht spans
    unwrap_tex_spans(soup)

    # Strip attributes from all tags
    for tag in body.find_all(True):
        strip_attributes(tag)

    # Get inner body content
    inner = "".join(str(child) for child in body.children)

    # Clean up excessive blank lines (3+ → 2)
    inner = re.sub(r"\n{3,}", "\n\n", inner)
    inner = inner.strip()

    cleaned_len = len(inner)
    savings = (1 - cleaned_len / original_len) * 100 if original_len else 0

    stats = {
        "original_chars": original_len,
        "cleaned_chars": cleaned_len,
        "savings_pct": savings,
        "exercises_removed": exercises_removed,
        # Rough token estimate: ~4 chars per token
        "original_tokens": original_len // 4,
        "cleaned_tokens": cleaned_len // 4,
    }

    return inner, stats


def main():
    parser = argparse.ArgumentParser(description="Clean XHTML for DeepL translation")
    parser.add_argument("xhtml_file", help="Path to XHTML file")
    parser.add_argument("--output", "-o", help="Output file path (default: <name>_clean.xhtml)")
    parser.add_argument("--in-place", action="store_true", help="Overwrite the input file")
    args = parser.parse_args()

    input_path = Path(args.xhtml_file)
    if not input_path.exists():
        sys.exit(f"ERROR: File not found: {input_path}")

    content = input_path.read_text(encoding="utf-8")
    cleaned, stats = clean_xhtml(content)

    if args.in_place:
        output_path = input_path
    elif args.output:
        output_path = Path(args.output)
    else:
        output_path = input_path.with_stem(input_path.stem + "_clean")

    output_path.write_text(cleaned, encoding="utf-8")

    print(f"✅ {input_path.name} → {output_path.name}")
    print(f"   Original : ~{stats['original_tokens']:,} tokens ({stats['original_chars']:,} chars)")
    print(f"   Cleaned  : ~{stats['cleaned_tokens']:,} tokens ({stats['cleaned_chars']:,} chars)")
    print(f"   Savings  : {stats['savings_pct']:.0f}%")
    if stats["exercises_removed"]:
        print(f"   Exercises removed: {stats['exercises_removed']}")


if __name__ == "__main__":
    main()
