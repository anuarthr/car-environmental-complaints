"""The public pages: their links lead somewhere, and the front page quotes the measured figures.

The front page repeats figures that live in docs/findings.md and docs/results/. Without these
tests a new release could update one and leave the other behind.
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PAGES = [ROOT / "README.md", ROOT / "CLAUDE.md", *sorted((ROOT / "docs").rglob("*.md"))]

LINK = re.compile(r"\]\(([^)\s]+)\)|(?:src|srcset|href)=\"([^\"]+)\"")
FIGURE = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?%?")


def anchors(page):
    """The ids GitHub gives to the headings of a page."""
    headings = re.findall(r"^#+ (.+)$", page.read_text(encoding="utf-8"), re.MULTILINE)
    return {re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-") for heading in headings}


def leads_somewhere(page, link):
    path, _, anchor = link.partition("#")
    target = (page.parent / path).resolve() if path else page
    return target.exists() and (not anchor or anchor in anchors(target))


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.relative_to(ROOT).as_posix())
def test_every_relative_link_leads_somewhere(page):
    links = [a or b for a, b in LINK.findall(page.read_text(encoding="utf-8"))]
    relative = [link for link in links if not link.startswith(("https://", "http://"))]

    assert [link for link in relative if not leads_somewhere(page, link)] == []


def results_part():
    """What the front page says about the data, without the addresses of its links."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    part, heading, _ = readme.partition("\n## How it works\n")
    assert heading, "The README no longer has a 'How it works' section"
    return re.sub(r"\]\([^)]*\)", "]", part)


def test_every_figure_on_the_front_page_is_in_the_findings():
    findings = (ROOT / "docs" / "findings.md").read_text(encoding="utf-8")

    assert set(FIGURE.findall(results_part())) - set(FIGURE.findall(findings)) == set()


def test_the_headline_quotes_the_recorded_result():
    recorded = ROOT / "docs" / "results" / "q0_on_time_overall.json"
    overall = json.loads(recorded.read_text(encoding="utf-8"))["show"][0]
    headline = re.search(r"^\*\*(.+?)\*\*$", results_part(), re.MULTILINE | re.DOTALL).group(1)

    assert FIGURE.findall(headline) == [
        f"{overall[column]:.0f}%"
        for column in ("pct_on_time_per_car", "pct_within_legal_term", "pct_within_double_term")
    ]
