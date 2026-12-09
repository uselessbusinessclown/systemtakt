"""Der Knotenplan (itf_knotenzeit, itf_ergebnis) erfüllt die Bedingungen des Modells.

Das sind die Nebenbedingungen aus src/lib/pesp_sym.py, hier unabhängig vom Optimierer
an der gespeicherten Lösung nachgerechnet.
"""
import collections


def test_anker_berlin_auf_null(knoten):
    assert knoten["Berlin Hbf"][0] == 0


def test_knotenminuten_im_halbstundentakt(knoten):
    for name, (m, *_) in knoten.items():
        assert 0 <= m < 30, name


def test_fenster_im_erlaubten_bereich(knoten):
    # pesp_sym.solve: off_lo=2, off_hi=5 — mindestens 4, höchstens 10 Minuten Übergang
    for name, (_, *offs) in knoten.items():
        for o in offs:
            assert 2 <= o <= 5, (name, offs)


def test_kanten_verbinden_nur_vollknoten(knoten, kanten):
    for k in kanten:
        assert k["a"] in knoten and k["b"] in knoten, (k["a"], k["b"])
        assert k["a"] != k["b"]


def test_jede_kante_nur_einmal(kanten):
    paare = collections.Counter(frozenset((k["a"], k["b"])) for k in kanten)
    assert [tuple(p) for p, n in paare.items() if n > 1] == []


def test_netz_zusammenhaengend(knoten, kanten):
    nachbarn = collections.defaultdict(set)
    for k in kanten:
        nachbarn[k["a"]].add(k["b"])
        nachbarn[k["b"]].add(k["a"])
    gesehen, offen = set(), ["Berlin Hbf"]
    while offen:
        n = offen.pop()
        if n not in gesehen:
            gesehen.add(n)
            offen.extend(nachbarn[n] - gesehen)
    assert gesehen == set(knoten)


def test_keine_kante_schneller_als_ihre_basiszeit(kanten):
    """Die harte Nebenbedingung der Studie: keine Beschleunigung (Ergebnis 1)."""
    for k in kanten:
        assert k["t_soll_r1"] >= k["t_basis"], (k["a"], k["b"])
        assert k["t_soll_r2"] >= k["t_basis"], (k["b"], k["a"])


def test_zuschlag_und_reserve_stimmen_mit_den_zeiten(kanten):
    for k in kanten:
        for r in ("r1", "r2"):
            z = k[f"t_soll_{r}"] - k["t_basis"]
            assert k[f"zuschlag_{r}"] == z, (k["a"], k["b"], r)
            assert abs(k[f"reserve_{r}"] - 100 * z / k["t_basis"]) <= 0.051, (k["a"], k["b"], r)


def test_taktbedingung_in_beiden_richtungen(knoten, kanten):
    """Abfahrt am Knoten a plus Soll-Fahrzeit trifft das Ankunftsfenster in b — modulo 30.

    Richtung 1 (a→b): (φb − a1b) − (φa + d1a) ≡ t_soll_r1
    Richtung 2 (b→a): (φa − a2a) − (φb + d2b) ≡ t_soll_r2
    Das ist die Bedingung, die in Fassung 3 nur in einer Richtung galt (CHANGELOG).
    """
    fehler = []
    for k in kanten:
        ma, a1a, d1a, a2a, d2a = knoten[k["a"]]
        mb, a1b, d1b, a2b, d2b = knoten[k["b"]]
        if ((mb - a1b) - (ma + d1a) - k["t_soll_r1"]) % 30:
            fehler.append((k["a"], k["b"], "r1"))
        if ((ma - a2a) - (mb + d2b) - k["t_soll_r2"]) % 30:
            fehler.append((k["b"], k["a"], "r2"))
    assert fehler == []


def test_basiszeit_nicht_unter_der_heute_schnellsten_fahrt(con, knoten, kanten):
    """t_basis ist nie kürzer als die schnellste heute gefahrene Fahrt zwischen den Knoten.

    Unabhängig nachgerechnet aus den GTFS-Halten (stop_time), wie in
    src/lib/knotenwahl.py: aufeinanderfolgende Vollknoten je Zuglauf.
    """
    nm = dict(con.execute("SELECT station_id, name FROM station"))
    s2st = dict(con.execute("SELECT stop_id, station_id FROM stop_station"))
    laeufe = collections.defaultdict(list)
    for tid, sid, arr, dep in con.execute(
            "SELECT trip_id, stop_id, arr, dep FROM stop_time ORDER BY trip_id, stop_seq"):
        laeufe[tid].append((nm[s2st[sid]], arr, dep))
    tmin = {}
    for p in laeufe.values():
        kn = [x for x in p if x[0] in knoten]
        for a, b in zip(kn, kn[1:]):
            dep = a[2] if a[2] is not None else a[1]
            arr = b[1] if b[1] is not None else b[2]
            if dep is None or arr is None:
                continue
            t = (arr - dep) // 60
            if 0 < t <= 500:
                key = frozenset((a[0], b[0]))
                tmin[key] = min(tmin.get(key, t), t)
    for k in kanten:
        key = frozenset((k["a"], k["b"]))
        assert key in tmin, f"keine heutige Fahrt {k['a']}–{k['b']}"
        assert k["t_basis"] >= tmin[key], (k["a"], k["b"], k["t_basis"], tmin[key])


def test_massnahme_folgt_der_reservegrenze(kanten):
    # src/12b_knotenplan.py: ab 14 % Reserve wird Überschussreserve ausgewiesen
    for k in kanten:
        q = max(k["reserve_r1"], k["reserve_r2"])
        erwartet = "taktkonform" if q <= 14 else "Überschussreserve"
        assert k["massnahme"].startswith(erwartet), (k["a"], k["b"], q, k["massnahme"])
