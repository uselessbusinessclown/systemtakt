"""Der Tagesfahrplan (fahrplan_zug, fahrplan_halt) hält den Knotenplan ein."""


def _zeit(h):
    return h["ab"] if h["ab"] is not None else h["an"]


def test_halte_lueckenlos_und_gezaehlt(zuege):
    for z, (zug, halte) in zuege.items():
        assert [h["folge"] for h in halte] == list(range(len(halte))), z
        assert zug["halte"] == len(halte), z


def test_start_und_ziel(zuege):
    for z, (zug, halte) in zuege.items():
        erster, letzter = halte[0], halte[-1]
        assert erster["an"] is None and erster["ab"] is not None, z
        assert letzter["ab"] is None and letzter["an"] is not None, z
        assert (erster["station"], letzter["station"]) == (zug["von"], zug["nach"]), z
        assert erster["ab"] == zug["abfahrt"] and letzter["an"] == zug["ankunft"], z
        assert zug["dauer"] == zug["ankunft"] - zug["abfahrt"], z


def test_abfahrten_im_betriebsfenster(zuege):
    # src/13_build_fahrplan.py: Abfahrt am Startbahnhof zwischen 5 und 23 Uhr
    for z, (zug, _) in zuege.items():
        assert 5 * 60 <= zug["abfahrt"] <= 23 * 60, z


def test_zeiten_steigen_entlang_des_laufs(zuege):
    for z, (_, halte) in zuege.items():
        for h in halte:
            if h["an"] is not None and h["ab"] is not None:
                assert h["ab"] >= h["an"], (z, h["station"])
        for v, n in zip(halte, halte[1:]):
            assert n["an"] > _zeit(v), (z, v["station"], n["station"])


def test_knotenkennzeichen(zuege, knoten):
    for z, (_, halte) in zuege.items():
        for h in halte:
            assert h["knoten"] == (1 if h["station"] in knoten else 0), (z, h["station"])


def test_halte_an_vollknoten_liegen_im_knotenfenster(zuege, knoten):
    """Jede Ankunft liegt auf φ − a1 oder φ − a2, jede Abfahrt auf φ + d1 oder φ + d2 (mod 30).

    Das ist die Knotengüte von 100 %, die docs/08 für diesen Plan ausweist.
    """
    fehler = []
    for z, (_, halte) in zuege.items():
        for h in halte:
            if h["station"] not in knoten:
                continue
            m, a1, d1, a2, d2 = knoten[h["station"]]
            if h["an"] is not None and (h["an"] - (m - a1)) % 30 and (h["an"] - (m - a2)) % 30:
                fehler.append((z, h["station"], "an", h["an"]))
            if h["ab"] is not None and (h["ab"] - (m + d1)) % 30 and (h["ab"] - (m + d2)) % 30:
                fehler.append((z, h["station"], "ab", h["ab"]))
    assert fehler[:10] == []


def test_uebergangszeit_an_durchfahrenen_vollknoten(zuege, knoten):
    # src/lib/fahrplan2.py: 4 ≤ Abfahrt − Ankunft < 34 an Zwischenknoten
    for z, (_, halte) in zuege.items():
        for h in halte[1:-1]:
            if h["station"] in knoten:
                assert 4 <= h["ab"] - h["an"] < 34, (z, h["station"], h["an"], h["ab"])


def test_knoten_zu_knoten_folgt_der_sollzeit(zuege, knoten, kanten):
    """Zwischen zwei Vollknoten braucht ein Zug die Soll-Fahrzeit oder ein Vielfaches von 30 mehr,
    nie weniger als die Basiszeit."""
    soll = {}
    for k in kanten:
        soll[(k["a"], k["b"])] = (k["t_soll_r1"], k["t_basis"])
        soll[(k["b"], k["a"])] = (k["t_soll_r2"], k["t_basis"])
    fehler = []
    for z, (_, halte) in zuege.items():
        kn = [h for h in halte if h["station"] in knoten]
        for a, b in zip(kn, kn[1:]):
            if (a["station"], b["station"]) not in soll:
                continue
            t_soll, t_basis = soll[(a["station"], b["station"])]
            d = b["an"] - a["ab"]
            if (d - t_soll) % 30 or d < t_basis:
                fehler.append((z, a["station"], b["station"], d, t_soll))
    assert fehler[:10] == []
