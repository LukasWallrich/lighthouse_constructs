"""
Lighthouse constructs — scrape "key terms / effects" lists from open textbooks.

Three source families are supported, each with a different shape:

    1. OpenStax  — chapter-level "Key Terms" pages with a clean <dl><dt><dd>
       glossary. Highest signal-to-noise.
       Examples used here:
         - Psychology 2e (chapter 12 = Social Psychology)
         - Principles of Microeconomics 3e (chapters 1-20)

    2. Lumen Learning glossaries — single back-matter glossary page with
       <p><strong>Term</strong> definition</p>. The Lumen "Principles of
       Social Psychology" course is the same Charles Stangor textbook that
       LibreTexts hosts, but Lumen exposes a flat 300+ term glossary that
       LibreTexts does not. Used here as a richer alternative source for
       social psychology.

    3. LibreTexts  — wiki-style book with no consolidated glossary for many
       titles (e.g. Essentials of Linguistics 2e). For these, we fall back
       to harvesting the subsection titles from each chapter page; these are
       the topical building blocks of the discipline rather than glossary
       entries, and the consumer of the data should treat them as such.

Run:    python scrape.py
Output: data/{social_psychology,microeconomics,linguistics}.json
"""

from __future__ import annotations

import html as html_lib
import json
import re
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable

import requests
from bs4 import BeautifulSoup

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

HEADERS = {"User-Agent": "lighthouse-constructs/0.1 (+research scraper)"}


@dataclass
class Construct:
    term: str
    definition: str
    source: str           # human-readable book title
    source_url: str       # page the term came from
    chapter: str | None = None   # e.g. "12: Social Psychology"


def _get(url: str) -> str:
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    # Some servers (Lumen) don't declare charset; trust apparent_encoding
    # over requests' ISO-8859-1 default to avoid UTF-8 mojibake.
    if not r.encoding or r.encoding.lower() == "iso-8859-1":
        r.encoding = r.apparent_encoding or "utf-8"
    return r.text


# ---------------------------------------------------------------------------
# OpenStax
# ---------------------------------------------------------------------------

def scrape_openstax_key_terms(book_slug: str, book_title: str,
                              chapters: Iterable[int],
                              chapter_titles: dict[int, str] | None = None,
                              ) -> list[Construct]:
    """Scrape per-chapter Key Terms pages from an OpenStax book."""
    out: list[Construct] = []
    chapter_titles = chapter_titles or {}
    for n in chapters:
        url = f"https://openstax.org/books/{book_slug}/pages/{n}-key-terms"
        html = _get(url)
        soup = BeautifulSoup(html, "html.parser")
        # OpenStax wraps each term in its own <dl><dt>...</dt><dd>...</dd></dl>
        ch_label = f"{n}"
        if n in chapter_titles:
            ch_label = f"{n}: {chapter_titles[n]}"
        for dl in soup.find_all("dl"):
            dt, dd = dl.find("dt"), dl.find("dd")
            if not dt or not dd:
                continue
            term = dt.get_text(" ", strip=True)
            defn = dd.get_text(" ", strip=True)
            if term and defn:
                out.append(Construct(term=term, definition=defn,
                                     source=book_title, source_url=url,
                                     chapter=ch_label))
        time.sleep(0.3)  # be polite
    return out


# ---------------------------------------------------------------------------
# Lumen Learning glossary
# ---------------------------------------------------------------------------

_LUMEN_TERM_RE = re.compile(r"^\s*([^:.]{2,80}?)[:.]\s+(.+)$", re.DOTALL)


def scrape_lumen_glossary(url: str, book_title: str) -> list[Construct]:
    """
    Lumen back-matter glossaries put each term in <p><strong>Term</strong>
    definition</p>. Some entries lack the colon between term and definition;
    in those cases the strong tag still cleanly delimits the term.
    """
    soup = BeautifulSoup(_get(url), "html.parser")
    out: list[Construct] = []
    for p in soup.find_all("p"):
        strong = p.find("strong")
        if not strong:
            continue
        term = strong.get_text(" ", strip=True).rstrip(":.").strip()
        # Definition = paragraph text minus the leading term
        full = p.get_text(" ", strip=True)
        defn = full[len(strong.get_text(" ", strip=True)):].lstrip(" :.").strip()
        if not term or not defn or len(term) > 80:
            continue
        out.append(Construct(term=term, definition=defn,
                             source=book_title, source_url=url))
    return out


# ---------------------------------------------------------------------------
# LibreTexts — section-title harvest (used when no glossary exists)
# ---------------------------------------------------------------------------

# Matches links like ".../03:_Phonetics/3.06:_The_International_Phonetic_Alphabet"
_SECTION_RE = re.compile(r">\s*([0-9]+\.[0-9]+):?\s+([^<]{3,100})<")


def scrape_libretexts_chapter_sections(chapter_url: str,
                                       book_title: str,
                                       chapter_label: str,
                                       ) -> list[Construct]:
    html = _get(chapter_url)
    seen: set[str] = set()
    out: list[Construct] = []
    chap_num = chapter_label.split(":", 1)[0].strip()
    for num, title in _SECTION_RE.findall(html):
        # Filter to sections that belong to *this* chapter
        if not num.startswith(f"{chap_num}."):
            continue
        title = html_lib.unescape(title).strip().rstrip(".")
        # De-noise common HTML artifacts
        title = re.sub(r"\s+", " ", title)
        key = f"{num} {title}"
        if key in seen:
            continue
        seen.add(key)
        out.append(Construct(
            term=title,
            definition=f"Section {num} of {chapter_label}.",
            source=book_title,
            source_url=chapter_url,
            chapter=chapter_label,
        ))
    return out


def scrape_libretexts_book_sections(book_root: str, book_title: str,
                                    chapters: list[tuple[str, str]],
                                    ) -> list[Construct]:
    """`chapters` is a list of (slug, label) pairs, e.g.
       ("03:_Phonetics", "3: Phonetics")."""
    out: list[Construct] = []
    for slug, label in chapters:
        url = f"{book_root.rstrip('/')}/{slug.replace(':', '%3A')}"
        out.extend(scrape_libretexts_chapter_sections(url, book_title, label))
        time.sleep(0.3)
    return out


# ---------------------------------------------------------------------------
# Domain wiring
# ---------------------------------------------------------------------------

# OpenStax Psychology 2e — chapter 12 is Social Psychology. We also pull
# Chapter 14 (Stress, Lifestyle, and Health) and 15 (Psych Disorders) terms
# selectively below if needed; for the social-psych domain we stick to ch12.
PSYCH_2E_CH_TITLES = {12: "Social Psychology"}

# OpenStax Principles of Microeconomics 3e — 20 chapters confirmed live.
MICRO_3E_CH_TITLES = {
    1: "Welcome to Economics!",
    2: "Choice in a World of Scarcity",
    3: "Demand and Supply",
    4: "Labor and Financial Markets",
    5: "Elasticity",
    6: "Consumer Choices",
    7: "Production, Costs, and Industry Structure",
    8: "Perfect Competition",
    9: "Monopoly",
    10: "Monopolistic Competition and Oligopoly",
    11: "Monopoly and Antitrust Policy",
    12: "Environmental Protection and Negative Externalities",
    13: "Positive Externalities and Public Goods",
    14: "Labor Markets and Income",
    15: "Poverty and Economic Inequality",
    16: "Information, Risk, and Insurance",
    17: "Financial Markets",
    18: "Public Economy",
    19: "International Trade",
    20: "Globalization and Protectionism",
}

# LibreTexts Essentials of Linguistics 2e — 14 main chapters.
LING_BOOK_ROOT = ("https://socialsci.libretexts.org/Bookshelves/Linguistics/"
                  "Essentials_of_Linguistics_2e_(Anderson_et_al.)")
LING_CHAPTERS = [
    ("01:_Human_Language_and_Language_Science", "1: Human Language and Language Science"),
    ("02:_Language_Power_and_Privilege",         "2: Language, Power, and Privilege"),
    ("03:_Phonetics",                             "3: Phonetics"),
    ("04:_Phonology",                             "4: Phonology"),
    ("05:_Morphology",                            "5: Morphology"),
    ("06:_Syntax",                                "6: Syntax"),
    ("07:_Semantics",                             "7: Semantics"),
    ("08:_Pragmatics",                            "8: Pragmatics"),
    ("09:_Reclaiming_Indigenous_Languages",       "9: Reclaiming Indigenous Languages"),
    ("10:_Language_Variation_and_Change",         "10: Language Variation and Change"),
    ("11:_Child_Language_Acquisition",            "11: Child Language Acquisition"),
    ("12:_Adult_Language_Learning",               "12: Adult Language Learning"),
    ("13:_Psycholinguistics_and_Neurolinguistics_In_progress",
                                                  "13: Psycholinguistics and Neurolinguistics"),
    ("14:_Historical_Linguistics",                "14: Historical Linguistics"),
]


def write(domain: str, items: list[Construct]) -> None:
    path = DATA_DIR / f"{domain}.json"
    path.write_text(json.dumps([asdict(c) for c in items], indent=2,
                               ensure_ascii=False))
    print(f"  wrote {len(items):4d} constructs -> {path}")


def main() -> None:
    print("Social psychology")
    sp_openstax = scrape_openstax_key_terms(
        "psychology-2e", "OpenStax Psychology 2e",
        chapters=[12], chapter_titles=PSYCH_2E_CH_TITLES,
    )
    sp_lumen = scrape_lumen_glossary(
        "https://courses.lumenlearning.com/atd-herkimer-socialpsychology/back-matter/glossary/",
        "Stangor, Principles of Social Psychology (Lumen)",
    )
    write("social_psychology", sp_openstax + sp_lumen)

    print("Microeconomics")
    micro = scrape_openstax_key_terms(
        "principles-microeconomics-3e", "OpenStax Principles of Microeconomics 3e",
        chapters=range(1, 21), chapter_titles=MICRO_3E_CH_TITLES,
    )
    write("microeconomics", micro)

    print("Linguistics")
    ling = scrape_libretexts_book_sections(
        LING_BOOK_ROOT, "LibreTexts Essentials of Linguistics 2e (Anderson et al.)",
        LING_CHAPTERS,
    )
    write("linguistics", ling)


if __name__ == "__main__":
    main()
