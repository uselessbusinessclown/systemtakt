"""Der exakte Optimierer (src/lib/pesp_sym.py) an kleinen Netzen mit bekannter Lösung."""
import pytest

pytest.importorskip("scipy")
import pesp_sym  # noqa: E402


def _kante(a, b, t, w=1.0):
    return (a, b, t, t, w, 0.0, w, 0.0)


def _pruefe_taktbedingung(r):
    phi, off = r["phi"], r["offsets"]
    for a, b, t, r1, r2, *_ in r["kanten"]:
        assert r1 >= t and r2 >= t
        assert ((phi[b] - off[b]["a1"]) - (phi[a] + off[a]["d1"]) - r1) % 30 == 0
        assert ((phi[a] - off[a]["a2"]) - (phi[b] + off[b]["d2"]) - r2) % 30 == 0
    for o in off.values():
        assert all(2 <= v <= 5 for v in o.values())


def test_einzelkante_ohne_reserve_wenn_die_fenster_reichen():
    """Hin und zurück müssen zusammen ein Vielfaches von 30 ergeben:
    2·T + (a1_b + d1_a + a2_a + d2_b) ≡ 0 (mod 30), mit Fenstern von je 2 bis 5 Minuten.
    Für T = 37 reicht eine Fenstersumme von 16 — kein Zuschlag nötig."""
    r = pesp_sym.solve([_kante("A", "B", 37)], anchor="A", time_limit=30)
    assert r is not None and r["optimal"]
    assert r["phi"]["A"] == 0
    (_, _, _, r1, r2, p1, p2, *_), = r["kanten"]
    assert (p1, p2) == (0, 0)
    assert r["reserve_pct"] == 0
    _pruefe_taktbedingung(r)


def test_einzelkante_mit_minimalem_zuschlag():
    """Für T = 64 bräuchte es eine Fenstersumme von 22, erlaubt sind höchstens 20.
    Der kleinste Ausweg sind zwei Minuten Zuschlag, verteilt auf beide Richtungen."""
    r = pesp_sym.solve([_kante("A", "B", 64)], anchor="A", time_limit=30)
    assert r is not None and r["optimal"]
    (_, _, _, r1, r2, p1, p2, *_), = r["kanten"]
    assert p1 + p2 == 2
    _pruefe_taktbedingung(r)


def test_kreis_erzwingt_reserve_und_bleibt_taktkonform():
    """Ein Dreieck mit unpassenden Fahrzeiten kann nicht ohne Zuschlag schließen."""
    rows = [_kante("A", "B", 31), _kante("B", "C", 31), _kante("A", "C", 31)]
    r = pesp_sym.solve(rows, anchor="A", time_limit=30)
    assert r is not None and r["optimal"]
    assert r["kosten"] > 0
    _pruefe_taktbedingung(r)


def test_anker_verschiebt_nur():
    """Der Anker ändert den Zielfunktionswert nicht (Ergebnis 3 der Studie)."""
    rows = [_kante("A", "B", 31), _kante("B", "C", 44), _kante("A", "C", 58), _kante("C", "D", 27)]
    werte = {pesp_sym.solve(rows, anchor=a, time_limit=30)["kosten"] for a in "ABCD"}
    assert len(werte) == 1
