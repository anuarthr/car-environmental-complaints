"""Draw the front page's chart: complaints answered on time, by CAR's label and by the law.

uv run python -m chart_build    # redraw docs/images/on-time-light.svg and on-time-dark.svg

The figures come from docs/results/, the recorded output of two queries in transform/analyses/.
Drawing therefore needs neither the network nor Google Cloud, and a new release shows up as a
diff to review in the results and in the chart.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

RESULTS = Path("docs") / "results"
IMAGES = Path("docs") / "images"

# Narrow for its text size, so that it can still be read at the width of a phone.
WIDTH, HEIGHT = 640, 410
LEFT, RIGHT, TOP, BOTTOM = 54, 470, 88, 346
YEARS_BETWEEN_TICKS = 2

# GitHub shows one file or the other, following the reader's theme, so each one paints the
# background it was designed for.
THEMES = {
    "light": {
        "surface": "#ffffff",
        "ink": "#191919",
        "muted": "#666666",
        "grid": "#e7e7e7",
        "car": "#257de0",
        "legal": "#f47230",
    },
    "dark": {
        "surface": "#0d1117",
        "ink": "#efefef",
        "muted": "#9c9c9c",
        "grid": "#303030",
        "car": "#338ced",
        "legal": "#e76624",
    },
}

SERIES = {
    "car": ("pct_on_time_per_car", "CAR's label"),
    "legal": ("pct_within_legal_term", "Within the legal term"),
}

Row = Mapping[str, Any]


def recorded_results(folder: Path) -> tuple[list[Row], Row]:
    """The half-years of q1 and the single row of q0, as `dbt show --output json` wrote them."""
    halves = json.loads((folder / "q1_answer_time.json").read_text(encoding="utf-8"))["show"]
    overall = json.loads((folder / "q0_on_time_overall.json").read_text(encoding="utf-8"))["show"]
    return halves, overall[0]


def middle_of(filed_half: str) -> float:
    """The middle of a half-year such as 2009-H1, in years."""
    year, half = filed_half.split("-H")
    return int(year) + (0.25 if half == "1" else 0.75)


def draw(halves: Sequence[Row], overall: Row, theme: str) -> str:
    drawn = sum(row["complaints"] for row in halves)
    if drawn != overall["complaints"]:
        raise ValueError(
            f"The overall figures cover {overall['complaints']} complaints and the half-years "
            f"{drawn}. Record both queries again on the same release."
        )

    color = THEMES[theme]
    first_year = int(middle_of(halves[0]["filed_half"]))
    last_year = int(middle_of(halves[-1]["filed_half"]))

    def x(year: float) -> float:
        return round(LEFT + (RIGHT - LEFT) * (year - first_year) / (last_year + 1 - first_year), 1)

    def y(share: float) -> float:
        return round(BOTTOM - (BOTTOM - TOP) * share / 100, 1)

    def text(at_x: float, at_y: float, content: str, *, size: int = 15, **attributes: str) -> str:
        attributes = {"fill": color["muted"]} | attributes
        extra = "".join(f' {name.replace("_", "-")}="{v}"' for name, v in attributes.items())
        return f'<text x="{at_x}" y="{at_y}" font-size="{size}"{extra}>{content}</text>'

    title = "Complaints answered on time, by half-year of filing"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{title}" '
        "font-family=\"-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, "
        'sans-serif">',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{color["surface"]}"/>',
        text(8, 26, title, size=19, fill=color["ink"], font_weight="600"),
        text(
            8,
            52,
            f"All years together: {overall['pct_on_time_per_car']}% by CAR's label, "
            f"{overall['pct_within_legal_term']}% within the legal term",
        ),
    ]

    for share in (0, 25, 50, 75, 100):
        parts.append(
            f'<line id="grid-{share}" x1="{LEFT}" x2="{RIGHT}" y1="{y(share)}" y2="{y(share)}" '
            f'stroke="{color["grid"]}"/>'
        )
        parts.append(text(LEFT - 8, y(share) + 5, f"{share}%", text_anchor="end"))
    for year in range(first_year, last_year + 1, YEARS_BETWEEN_TICKS):
        parts.append(text(x(year + 0.5), BOTTOM + 24, str(year), text_anchor="middle"))

    last = halves[-1]
    for series, (column, name) in SERIES.items():
        points = [(x(middle_of(row["filed_half"])), y(row[column])) for row in halves]
        end_x, end_y = points[-1]
        parts += [
            f'<polyline id="line-{series}" fill="none" stroke="{color[series]}" '
            'stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" '
            f'points="{" ".join(f"{px},{py}" for px, py in points)}"/>',
            f'<circle cx="{end_x}" cy="{end_y}" r="5" fill="{color[series]}" '
            f'stroke="{color["surface"]}" stroke-width="2"/>',
            text(RIGHT + 8, end_y - 2, name, fill=color["ink"], font_weight="600"),
            text(RIGHT + 8, end_y + 17, f"{last[column]}% in {last['filed_half']}"),
        ]

    source = f"{overall['complaints']:,} complaints, release of {overall['released_on']}"
    parts += [text(8, HEIGHT - 10, source, size=13), "</svg>"]
    return "\n".join(parts) + "\n"


def main() -> int:
    halves, overall = recorded_results(RESULTS)
    for theme in THEMES:
        path = IMAGES / f"on-time-{theme}.svg"
        path.write_text(draw(halves, overall, theme), encoding="utf-8", newline="\n")
        print(f"Wrote {path}")
    return 0
