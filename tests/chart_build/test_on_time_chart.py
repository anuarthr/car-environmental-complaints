"""The front page's chart, drawn from the recorded results of two analysis queries.

The small results below are invented, so each expected position follows from a round number.
"""

from pathlib import Path
from xml.etree import ElementTree

import pytest

from chart_build import on_time_chart

ROOT = Path(__file__).resolve().parents[2]
SVG = "{http://www.w3.org/2000/svg}"

OVERALL = {
    "released_on": "2024-02-01",
    "complaints": 100,
    "pct_on_time_per_car": 75.0,
    "pct_within_legal_term": 30.0,
    "pct_within_double_term": 42.5,
}


def half(name, car, legal, complaints=25):
    return {
        "filed_half": name,
        "complaints": complaints,
        "pct_on_time_per_car": car,
        "pct_within_legal_term": legal,
    }


HALVES = [
    half("2022-H1", 50.0, 0.0),
    half("2022-H2", 100.0, 25.0),
    half("2023-H1", 70.0, 35.0),
    half("2023-H2", 80.0, 60.0),
]


def drawn(halves=HALVES, overall=OVERALL):
    return ElementTree.fromstring(on_time_chart.draw(halves, overall, "light"))


def line_points(root, series):
    line = root.find(f".//{SVG}polyline[@id='line-{series}']")
    return [tuple(map(float, point.split(","))) for point in line.get("points").split()]


def grid_y(root, share):
    return float(root.find(f".//{SVG}line[@id='grid-{share}']").get("y1"))


def test_shares_are_drawn_to_the_scale_of_the_grid():
    root = drawn()

    car = [y for _, y in line_points(root, "car")]
    legal = [y for _, y in line_points(root, "legal")]

    assert car[:2] == [grid_y(root, 50), grid_y(root, 100)]
    assert legal[:2] == [grid_y(root, 0), grid_y(root, 25)]


def test_a_half_year_without_complaints_leaves_its_space():
    # The query returns no row for it, and drawing by position in the list would hide the gap.
    without_one = [HALVES[0], *HALVES[2:]]
    xs = [x for x, _ in line_points(drawn(without_one, OVERALL | {"complaints": 75}), "car")]

    assert xs[1] - xs[0] == pytest.approx(2 * (xs[2] - xs[1]), abs=0.2)


def test_the_text_quotes_the_recorded_figures():
    text = " ".join(node.text for node in drawn().iter(f"{SVG}text"))

    assert "75.0% by CAR's label" in text
    assert "30.0% within the legal term" in text
    assert "80.0% in 2023-H2" in text
    assert "60.0% in 2023-H2" in text
    assert "100 complaints" in text
    assert "2024-02-01" in text


def test_results_from_different_releases_are_refused():
    with pytest.raises(ValueError, match=r"100.*175"):
        on_time_chart.draw([*HALVES, half("2024-H1", 60.0, 40.0, 75)], OVERALL, "light")


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_the_published_chart_is_the_one_the_recorded_results_give(theme):
    halves, overall = on_time_chart.recorded_results(ROOT / "docs" / "results")
    published = ROOT / "docs" / "images" / f"on-time-{theme}.svg"

    assert published.read_text(encoding="utf-8") == on_time_chart.draw(halves, overall, theme)
