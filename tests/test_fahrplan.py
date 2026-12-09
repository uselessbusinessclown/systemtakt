"""Regressionstests gegen data/bahn.db: hält der ausgerollte Fahrplan, was die Studie verspricht?

Geprüft werden die beiden Zusagen, auf denen die Ergebnisse ruhen:

1. Knotendisziplin — jeder Halt an einem Vollknoten liegt exakt in dessen Fenster:
   Ankunft auf φ − a, Abfahrt auf φ + d, mit den Offsets der jeweiligen Fahrtrichtung
   (docs/03-knotenplan.md, docs/04-fahrplan.md).
2. Neubaufreiheit — keine Kante wird schneller befahren als heute. Geprüft auf drei
   Ebenen: Netzkanten im Knotenplan (`itf_ergebnis`), Knoten-zu-Knoten-Abschnitte im
   Fahrplan und jede einzelne Teilstrecke zwischen zwei Halten.

„Heute" ist dabei immer aus den GTFS-Rohtabellen der Datenbank (`stop_time`) bzw. aus
der daraus abgeleiteten Tabelle `kante` bestimmt, nicht aus den Zwischentabellen der
Optimierung.

Die Tests brauchen nur die Standardbibliothek:  python -m unittest discover -s tests -v
"""
import collections
import os
import pathlib
import sqlite3
import unittest

# SYSTEMTAKT_DB erlaubt, eine frisch gebaute Datenbank zu prüfen, ohne die eingecheckte zu ersetzen
DB = pathlib.Path(os.environ.get("SYSTEMTAKT_DB")
                  or pathlib.Path(__file__).resolve().parent.parent / "data" / "bahn.db")
TAKT = 30           # Knotenminuten wiederholen sich halbstündlich (:14 / :44)
ZEIGE = 10          # so viele Verstöße nennt eine Fehlermeldung höchstens


def _verstoesse(liste):
    kopf = f"{len(liste)} Verstöße, die ersten {min(len(liste), ZEIGE)}:\n  "
    return kopf + "\n  ".join(str(x) for x in liste[:ZEIGE])


class Fahrplandaten(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not DB.exists():
            raise unittest.SkipTest(f"{DB} fehlt")
        con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        cur = con.cursor()

        cls.knoten = {
            name: {"phi": phi, "a1": a1, "d1": d1, "a2": a2, "d2": d2}
            for name, phi, a1, d1, a2, d2 in cur.execute(
                "SELECT name, knotenminute, off_a1, off_d1, off_a2, off_d2 FROM itf_knotenzeit")
        }
        cls.ergebnis = list(cur.execute(
            "SELECT a, b, t_basis, t_soll_r1, t_soll_r2, zuschlag_r1, zuschlag_r2 FROM itf_ergebnis"))
        # Ri1 gilt in der gespeicherten Orientierung a→b, Ri2 in der Gegenrichtung
        cls.ri1 = {(a, b) for a, b, *_ in cls.ergebnis}
        cls.soll = {}
        for a, b, _, r1, r2, _, _ in cls.ergebnis:
            cls.soll[(a, b)] = r1
            cls.soll[(b, a)] = r2

        cls.kante_heute = {}
        for a, b, t in cur.execute("SELECT a, b, t_min FROM kante"):
            cls.kante_heute[(a, b)] = t
            cls.kante_heute[(b, a)] = t

        cls.zuege = collections.defaultdict(list)
        for row in cur.execute(
                "SELECT zug_id, folge, station, an, ab, knoten FROM fahrplan_halt ORDER BY zug_id, folge"):
            cls.zuege[row[0]].append(row)
        cls.zug_ids = {z for (z,) in cur.execute("SELECT zug_id FROM fahrplan_zug")}

        # Heutige Fahrten, Halt für Halt mit Bahnhofsnamen
        s2st = dict(cur.execute("SELECT stop_id, station_id FROM stop_station"))
        name = dict(cur.execute("SELECT station_id, name FROM station"))
        cls.heute = collections.defaultdict(list)
        for tid, _, sid, arr, dep in cur.execute(
                "SELECT trip_id, stop_seq, stop_id, arr, dep FROM stop_time ORDER BY trip_id, stop_seq"):
            cls.heute[tid].append((name[s2st[sid]], arr, dep))
        con.close()

    # ------------------------------------------------------------------ Hilfen
    def richtung(self, a, b):
        return 1 if (a, b) in self.ri1 else 2

    def knotenhalte(self, halte):
        """Vollknotenhalte eines Zuges, je mit Fahrtrichtung für Ankunft und Abfahrt.

        Die Richtung ergibt sich aus der Netzkante zum vorigen bzw. nächsten Vollknoten;
        am ersten und letzten Knoten eines Laufwegs aus der einzigen anliegenden Kante.
        """
        k = [h for h in halte if h[5]]
        for i, h in enumerate(k):
            vor = k[i - 1][2] if i > 0 else None
            nach = k[i + 1][2] if i + 1 < len(k) else None
            r_an = self.richtung(vor, h[2]) if vor else (self.richtung(h[2], nach) if nach else 1)
            r_ab = self.richtung(h[2], nach) if nach else (self.richtung(vor, h[2]) if vor else 1)
            yield h, r_an, r_ab

    # ------------------------------------------------------ Grundkonsistenz
    def test_tabellen_nicht_leer(self):
        self.assertEqual(len(self.knoten), 20, "Knotenplan hat nicht 20 Vollknoten")
        self.assertEqual(len(self.ergebnis), 68, "Kantenplan hat nicht 68 Netzkanten")
        self.assertTrue(self.zuege, "fahrplan_halt ist leer")

    def test_halte_gehoeren_zu_zuegen(self):
        self.assertEqual(set(self.zuege), self.zug_ids,
                         "fahrplan_halt und fahrplan_zug beschreiben nicht dieselben Züge")

    def test_knotenkennzeichen_stimmt(self):
        falsch = [(z, h[2], h[5]) for z, halte in self.zuege.items() for h in halte
                  if bool(h[5]) != (h[2] in self.knoten)]
        self.assertFalse(falsch, _verstoesse(falsch))

    def test_zeiten_laufen_vorwaerts(self):
        falsch = []
        for z, halte in self.zuege.items():
            if halte[0][3] is not None or halte[-1][4] is not None:
                falsch.append((z, "Start hat Ankunft oder Ziel hat Abfahrt"))
            for h in halte[1:-1]:
                if h[3] is None or h[4] is None or h[4] < h[3]:
                    falsch.append((z, h[2], h[3], h[4]))
            for p, q in zip(halte, halte[1:]):
                if q[3] <= p[4]:
                    falsch.append((z, p[2], q[2], p[4], q[3]))
        self.assertFalse(falsch, _verstoesse(falsch))

    # ---------------------------------------------------- 1. Knotendisziplin
    def test_jeder_knotenhalt_liegt_im_fenster(self):
        falsch = []
        geprueft = 0
        for z, halte in self.zuege.items():
            for h, r_an, r_ab in self.knotenhalte(halte):
                k = self.knoten[h[2]]
                if h[3] is not None:
                    geprueft += 1
                    soll = (k["phi"] - k[f"a{r_an}"]) % TAKT
                    if h[3] % TAKT != soll:
                        falsch.append((z, h[2], "an", h[3], f"Ri{r_an}", f"soll :{soll:02d}/:{soll + TAKT:02d}"))
                if h[4] is not None:
                    geprueft += 1
                    soll = (k["phi"] + k[f"d{r_ab}"]) % TAKT
                    if h[4] % TAKT != soll:
                        falsch.append((z, h[2], "ab", h[4], f"Ri{r_ab}", f"soll :{soll:02d}/:{soll + TAKT:02d}"))
        self.assertGreater(geprueft, 0)
        self.assertFalse(falsch, _verstoesse(falsch))

    def test_knotenfenster_sind_plausibel(self):
        """Offsets klein und nicht negativ, sonst ist ein „Fenster" keins."""
        falsch = [(n, k) for n, k in self.knoten.items()
                  if not (0 <= k["phi"] < 60 and all(0 <= k[o] <= 10 for o in ("a1", "d1", "a2", "d2")))]
        self.assertFalse(falsch, _verstoesse(falsch))

    # ------------------------------------------- 2. nicht schneller als heute
    def test_netzkanten_soll_nicht_unter_basis(self):
        falsch = []
        for a, b, basis, r1, r2, z1, z2 in self.ergebnis:
            if r1 < basis or r2 < basis:
                falsch.append((a, b, basis, r1, r2))
            if (r1 - basis, r2 - basis) != (z1, z2):
                falsch.append((a, b, "Zuschlag passt nicht zu Soll − Basis", z1, z2))
        self.assertFalse(falsch, _verstoesse(falsch))

    def test_netzkanten_basis_nicht_unter_heutiger_bestzeit(self):
        """t_basis ist nie kürzer als die schnellste heutige Fahrt zwischen den beiden Knoten."""
        ziele = collections.defaultdict(set)
        for a, b, *_ in self.ergebnis:
            ziele[a].add(b)
            ziele[b].add(a)
        best = {}
        for halte in self.heute.values():
            pos = {}
            for i, (s, arr, dep) in enumerate(halte):
                if s in ziele:
                    for vor in ziele[s] & pos.keys():
                        j = pos[vor]
                        ab = halte[j][2] if halte[j][2] is not None else halte[j][1]
                        an = arr if arr is not None else dep
                        if ab is None or an is None:
                            continue
                        t = (an - ab) // 60
                        if t > 0:
                            k = frozenset((vor, s))
                            best[k] = min(best.get(k, t), t)
                    pos[s] = i
        falsch, ohne = [], []
        for a, b, basis, *_ in self.ergebnis:
            heute = best.get(frozenset((a, b)))
            if heute is None:
                ohne.append((a, b))
            elif basis < heute:
                falsch.append((a, b, f"t_basis {basis}", f"heute bestens {heute}"))
        self.assertFalse(ohne, "Netzkanten ohne heutige Fahrt: " + _verstoesse(ohne))
        self.assertFalse(falsch, _verstoesse(falsch))

    def test_knotenabschnitte_im_fahrplan_nicht_unter_soll(self):
        falsch = []
        for z, halte in self.zuege.items():
            k = [h for h in halte if h[5]]
            for p, q in zip(k, k[1:]):
                soll = self.soll.get((p[2], q[2]))
                if soll is None:
                    falsch.append((z, p[2], q[2], "keine Netzkante"))
                elif q[3] - p[4] < soll:
                    falsch.append((z, p[2], q[2], q[3] - p[4], f"soll ≥ {soll}"))
        self.assertFalse(falsch, _verstoesse(falsch))

    def test_keine_teilstrecke_schneller_als_heute(self):
        falsch = []
        for z, halte in self.zuege.items():
            for p, q in zip(halte, halte[1:]):
                heute = self.kante_heute.get((p[2], q[2]))
                if heute is None:
                    falsch.append((z, p[2], q[2], "heute keine direkte Verbindung"))
                elif q[3] - p[4] < heute:
                    falsch.append((z, p[2], q[2], q[3] - p[4], f"heute bestens {heute}"))
        self.assertFalse(falsch, _verstoesse(falsch))


if __name__ == "__main__":
    unittest.main()
