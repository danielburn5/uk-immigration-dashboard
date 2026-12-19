#!/usr/bin/env python3
"""Build the static claim pages, legacy share aliases, and sitemap."""

import argparse
from dataclasses import dataclass
from datetime import date
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
import re
from struct import unpack
from urllib.parse import urljoin
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parent.parent
SITE = "https://ukimmigration.info"
SITE_NAME = "UK Migration in Context"
SITEMAP_NAMESPACE = "http://www.sitemaps.org/schemas/sitemap/0.9"
CARD_FIELDS = {
    ("span", "verdict"): "verdict",
    ("p", "claim-summary"): "summary",
    ("div", "claim-detail-body"): "reasoning",
    ("div", "reference"): "source",
    ("span", "evidence-context"): "evidence_context",
}


def plain_text(fragment):
    return " ".join(unescape(re.sub(r"<[^>]+>", "", fragment)).split())


@dataclass
class Capture:
    field: str
    tag: str
    start: int
    depth: int = 1


class ClaimCards(HTMLParser):
    """Capture the existing card markup so the assessments have one source."""

    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source = source
        self.line_offsets = [0] + [m.end() for m in re.finditer("\n", source)]
        self.cards = []
        self.card = None
        self.capture = None
        self.feed(source)
        self.close()
        if self.card is not None or not self.cards:
            raise ValueError("claims.html must contain complete claim cards")

    def source_offset(self):
        line, column = self.getpos()
        return self.line_offsets[line - 1] + column

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if self.card is None:
            if tag == "article" and attrs.get("data-claim-number"):
                self.card = {
                    "number": attrs["data-claim-number"],
                    "id": attrs.get("id", ""),
                    "published": attrs.get("data-published"),
                    "modified": attrs.get("data-modified"),
                }
            return

        classes = (attrs.get("class") or "").split()
        if tag == "a" and "evidence-link" in classes:
            self.card["evidence_url"] = attrs.get("href", "")
        if tag == "a" and self.capture and self.capture.field == "title":
            self.card["title_url"] = attrs.get("href", "")
        if self.capture:
            if tag == self.capture.tag:
                self.capture.depth += 1
            return

        field = "title" if tag == "h3" else next(
            (CARD_FIELDS[tag, name] for name in classes if (tag, name) in CARD_FIELDS), None
        )
        if field:
            if field == "verdict":
                self.card["verdict_class"] = " ".join(classes)
            self.capture = Capture(field, tag, self.source_offset() + len(self.get_starttag_text()))

    def handle_endtag(self, tag):
        if self.capture and tag == self.capture.tag:
            self.capture.depth -= 1
            if self.capture.depth == 0:
                self.card[self.capture.field] = self.source[self.capture.start:self.source_offset()].strip()
                self.capture = None
        if tag == "article" and self.card is not None:
            if self.capture:
                raise ValueError(f"Incomplete {self.capture.field} in claim {self.card['id']}")
            self.cards.append(self.card)
            self.card = None


class PageMetadata(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.canonicals = []
        self.noindex = False
        self.redirect = False
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "link" and "canonical" in attrs.get("rel", "").lower().split():
            self.canonicals.append(attrs.get("href"))
        if tag == "meta":
            if attrs.get("name", "").lower() in {"robots", "googlebot", "bingbot"}:
                directives = re.split(r"[\s,]+", attrs.get("content", "").lower())
                self.noindex |= any(value in directives for value in ("noindex", "none"))
            self.redirect |= attrs.get("http-equiv", "").lower() == "refresh"


def claim_path(card):
    return f"/claim/{card['number']}/"


def date_value(card, key):
    value = card[key]
    if value is None:
        return None
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError(f"Expected an ISO calendar date for {key} on claim {card['id']}")
    return parsed


def claim_dates(published, modified):
    lines = []
    for label, day in (("Published", published), ("Updated", modified)):
        if day is not None:
            lines.append(f'{label} <time datetime="{day.isoformat()}">{day.day} {day:%B %Y}</time>')
    return f'<p class="claim-dates">{" · ".join(lines)}</p>' if lines else ""


def social_metadata(card):
    title = plain_text(card["title"])
    verdict = plain_text(card["verdict"])
    summary = plain_text(card["summary"])
    path = claim_path(card)
    image_path = f"/assets/claim-previews/{card['id']}.png"
    image = SITE + image_path
    with (ROOT / image_path.lstrip("/")).open("rb") as artwork:
        header = artwork.read(24)
    if len(header) != 24 or header[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
        raise ValueError(f"Expected a PNG preview at {image_path}")
    width, height = unpack(">II", header[16:24])

    social_title = f"{title} — {verdict}"
    alt = f"{verdict}. {title}"
    lines = [
        f"<title>{escape(title)} | {SITE_NAME}</title>",
        f'<meta name="description" content="{escape(f"{verdict}. {summary}")}">',
        f'<link rel="canonical" href="{SITE}{path}">',
    ]
    for prop, value in {
        "type": "article", "site_name": SITE_NAME, "title": social_title,
        "description": summary, "url": SITE + path, "image": image, "image:secure_url": image,
        "image:type": "image/png", "image:width": str(width), "image:height": str(height),
        "image:alt": alt,
    }.items():
        lines.append(f'<meta property="og:{prop}" content="{escape(value)}">')
    for name, value in {
        "card": "summary_large_image", "title": social_title, "description": summary,
        "image": image, "image:alt": alt,
    }.items():
        lines.append(f'<meta name="twitter:{name}" content="{escape(value)}">')
    return "\n".join(lines)


def standalone_claim(card, metadata, dates):
    title = escape(plain_text(card["title"]))
    dates_html = f"\n    {dates}" if dates else ""
    sources_heading = "Sources"
    evidence_html = ""
    if card.get("evidence_url"):
        sources_heading = "Sources and dashboard evidence"
        evidence_url = escape(urljoin("/", card["evidence_url"]))
        evidence_html = f'\n      <a class="evidence-link" href="{evidence_url}">View the dashboard evidence →</a>'
        if card.get("evidence_context"):
            evidence_html += f"\n      <p>{card['evidence_context']}</p>"
    return f"""<!doctype html>
<!-- Generated by scripts/generate_claim_pages.py from claims.html. -->
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#003d50">
{metadata}
<link rel="icon" type="image/svg+xml" href="/assets/favicon.svg?v=2">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png?v=2">
<link rel="apple-touch-icon" sizes="180x180" href="/assets/apple-touch-icon.png?v=2">
<link rel="stylesheet" href="/css/styles.css?v=standalone-claims-1">
</head>
<body>
<header class="sitebar">
  <div class="shell">
    <a class="brand" href="/">UK Migration <span style="color:#83cabc">/ In Context</span></a>
    <nav aria-label="Main navigation">
      <a href="/">Overview</a>
      <a href="/explore.html">Migration trends</a>
      <a href="/small-boats.html">Small boats &amp; asylum</a>
      <a href="/claims.html">Claim checks</a>
      <a href="/about.html">Why I built this</a>
      <a href="/feedback.html">Feedback</a>
    </nav>
  </div>
</header>
<main class="shell">
  <article class="claim standalone-claim" id="{card['id']}" data-claim-number="{card['number']}">
    <h1>{title}</h1>
    <span class="{escape(card['verdict_class'])}">{card['verdict']}</span>{dates_html}
    <p class="claim-summary">{card['summary']}</p>
    <section aria-labelledby="reasoning">
      <h2 id="reasoning">Reasoning and limitations</h2>
      <div class="standalone-claim-reasoning">{card['reasoning']}</div>
    </section>
    <section aria-labelledby="sources">
      <h2 id="sources">{sources_heading}</h2>
      <p>{card['source']}</p>{evidence_html}
    </section>
    <div class="standalone-claim-actions">
      <button type="button" class="share-claim"><span>Share this claim</span></button>
      <a href="/claims.html">All claim checks →</a>
    </div>
  </article>
</main>
<footer class="foot">
  <div class="shell"><span>{SITE_NAME}</span><a href="/feedback.html">Report an error or send feedback</a></div>
</footer>
<script src="/js/share.js?v=claim-links-2"></script>
</body>
</html>
"""


def legacy_share_page(card, metadata):
    path = claim_path(card)
    return f"""<!doctype html>
<!-- Generated by scripts/generate_claim_pages.py from claims.html. -->
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{metadata}
<meta http-equiv="refresh" content="0;url={SITE}{path}">
</head>
<body>
<main><p><a href="{SITE}{path}">Read the full claim check</a></p></main>
</body>
</html>
"""


def indexable_pages():
    for path in sorted(ROOT.rglob("*.html")):
        relative = path.relative_to(ROOT)
        if any(part.startswith((".", "_")) for part in relative.parts):
            continue
        if relative.parts[0] in {"claim", "claim-previews"} or relative.name == "404.html":
            continue
        head = PageMetadata(path)
        if head.noindex or head.redirect:
            continue
        if len(head.canonicals) != 1:
            raise ValueError(f"{relative} needs one canonical URL or an explicit noindex")
        route = relative.as_posix().removesuffix("index.html") if relative.name == "index.html" else relative.as_posix()
        expected = f"{SITE}/{route}"
        if head.canonicals[0] == expected:
            yield expected, None


def make_sitemap(entries):
    ET.register_namespace("", SITEMAP_NAMESPACE)
    root = ET.Element(f"{{{SITEMAP_NAMESPACE}}}urlset")
    for url, modified in sorted(entries):
        item = ET.SubElement(root, f"{{{SITEMAP_NAMESPACE}}}url")
        ET.SubElement(item, f"{{{SITEMAP_NAMESPACE}}}loc").text = url
        if modified is not None:
            ET.SubElement(item, f"{{{SITEMAP_NAMESPACE}}}lastmod").text = modified.isoformat()
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="unicode", xml_declaration=True) + "\n"


def outputs():
    cards = ClaimCards((ROOT / "claims.html").read_text(encoding="utf-8")).cards
    entries = list(indexable_pages())
    files = {}
    for card in cards:
        if not re.fullmatch(r"(?!000)\d{3}", card["number"]) or not re.fullmatch(r"claim-[a-z0-9-]+", card["id"]):
            raise ValueError(f"Invalid permanent ID for claim {card['id']}")
        path = claim_path(card)
        canonical_file = Path(path.lstrip("/")) / "index.html"
        legacy_file = Path("claim-previews") / f"{card['id']}.html"
        if canonical_file in files or legacy_file in files:
            raise ValueError(f"Duplicate claim ID or number for {card['id']}")
        for field in ("title", "verdict", "summary", "reasoning", "source"):
            if not card.get(field):
                raise ValueError(f"Missing {field} for claim {card['id']}")
        if card.get("title_url") != path:
            raise ValueError(f"Link the heading of {card['id']} to {path} in claims.html")
        published = date_value(card, "published")
        modified = date_value(card, "modified")
        if published and modified and modified < published:
            raise ValueError(f"Modification precedes publication for {card['id']}")
        metadata = social_metadata(card)
        files[canonical_file] = standalone_claim(card, metadata, claim_dates(published, modified))
        files[legacy_file] = legacy_share_page(card, metadata)
        entries.append((SITE + path, modified))

    existing_claim_pages = {
        path.relative_to(ROOT)
        for pattern in ("claim/*/index.html", "claim-previews/*.html")
        for path in ROOT.glob(pattern)
    }
    orphaned_pages = sorted(existing_claim_pages - files.keys())
    if orphaned_pages:
        raise ValueError("Existing claim URLs have no source card: " + ", ".join(map(str, orphaned_pages)))

    files[Path("sitemap.xml")] = make_sitemap(entries)
    files[Path("robots.txt")] = f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n"
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if checked-in output has drifted")
    args = parser.parse_args()
    files = outputs()
    stale = []
    for path, content in files.items():
        target = ROOT / path
        if args.check:
            if not target.is_file() or target.read_text(encoding="utf-8") != content:
                stale.append(str(path))
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
    if stale:
        parser.exit(1, "Regenerate with python3 scripts/generate_claim_pages.py:\n" + "\n".join(stale) + "\n")
    print(f"{'Checked' if args.check else 'Generated'} {len(files)} files.")


if __name__ == "__main__":
    main()
