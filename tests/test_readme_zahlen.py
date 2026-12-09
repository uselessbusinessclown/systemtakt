"""Die Kennzahlen im README stimmen mit der Datenbank überein.

Fassung 4 hat gezeigt, wie leicht eine Zahl im Text stehen bleibt, während der Plan sich
ändert (die 6,6 % Reserve galten noch, als die Datenbank 8,1 % hielt). Diese Tests
lesen die Zahl aus dem README und vergleichen sie mit dem, was die Datenbank sagt.
"""
import re

import pytest

from conftest import ROOT

README = (ROOT / "README.md").read_text(encoding="utf-8")


def _zahl(muster):
    m = re.search(muster, README)
    if not m:
        pytest.fail(f"Muster nicht im README gefunden: {muster}")
    return float(m.group(1).replace(".", "").replace(",", "."))


def _zahl_dezimal(muster):
    m = re.search(muster, README)
    if not m:
        pytest.fail(f"Muster nicht im README gefunden: {muster}")
    return float(m.group(1).replace(",", "."))


def test_knotenplan_zeile(con):
    assert _zahl(r"\*\*Knotenplan\*\* \| (\d+) Vollknoten") == \
        con.execute("SELECT COUNT(*) FROM itf_knotenzeit").fetchone()[0]
    assert _zahl(r"Vollknoten.*?(\d+) Netzkanten") == \
        con.execute("SELECT COUNT(*) FROM itf_ergebnis").fetchone()[0]


def test_fahrplan_zeile(con):
    zuege, halte = con.execute(
        "SELECT (SELECT COUNT(*) FROM fahrplan_zug), (SELECT COUNT(*) FROM fahrplan_halt)").fetchone()
    richtungen = con.execute("SELECT COUNT(DISTINCT linie || '/' || richtung) FROM fahrplan_zug").fetchone()[0]
    bahnhoefe = con.execute("SELECT COUNT(DISTINCT station) FROM fahrplan_halt").fetchone()[0]
    assert _zahl(r"\*\*Fahrplan\*\* \| ([\d.]+) Züge") == zuege
    assert _zahl(r"Züge und ([\d.]+) Halte") == halte
    assert _zahl(r"(\d+) Linienrichtungen") == richtungen
    assert _zahl(r"Linienrichtungen, (\d+) Bahnhöfe") == bahnhoefe


def test_datenbank_zeile(con):
    q = lambda sql: con.execute(sql).fetchone()[0]  # noqa: E731
    assert _zahl(r"\*\*Datenbank\*\* \| ([\d.]+) Bahnhöfe") == q("SELECT COUNT(*) FROM station")
    assert _zahl(r"Bahnhöfe \((\d+) in Deutschland\)") == q("SELECT COUNT(*) FROM station WHERE land_iso='DE'")
    assert _zahl(r"([\d.]+) Zugtrassen") == q("SELECT COUNT(*) FROM trip")
    assert _zahl(r"([\d.]+) Halte, [\d.]+ Streckenkanten") == q("SELECT COUNT(*) FROM stop_time")
    assert _zahl(r"([\d.]+) Streckenkanten") == q("SELECT COUNT(*) FROM kante")


def test_mittlere_reserve_ergebnis_1(con):
    """Ergebnis 1 nennt die mittlere Fahrzeitreserve; sie ist gewichtet über beide Richtungen."""
    ws = wr = 0.0
    for q1, q2, w in con.execute("SELECT reserve_r1, reserve_r2, gewicht FROM itf_ergebnis"):
        ws += 2 * w
        wr += w * (q1 + q2)
    behauptet = _zahl_dezimal(r"mittlere Fahrzeitreserve bei \*\*([\d,]+) %\*\*")
    assert round(wr / ws, 1) == behauptet
