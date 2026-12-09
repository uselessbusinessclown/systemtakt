"""Der Tagesfahrplan ist in sich stimmig und rastet zwischen Vollknoten auf die Soll-Zeit ein.

Ergänzt test_fahrplan.py (Knotenfenster, nichts schneller als heute) um die Zugebene.
"""
import collections
import unittest

from _daten import verbinden, verstoesse, zeilen


class Zuege(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        con = verbinden()
        cls.zug = {z["zug_id"]: z for z in zeilen(con, "SELECT * FROM fahrplan_zug")}
        cls.halte = collections.defaultdict(list)
        for h in zeilen(con, "SELECT * FROM fahrplan_halt ORDER BY zug_id, folge"):
            cls.halte[h["zug_id"]].append(h)
        cls.knoten = {n for (n,) in con.execute("SELECT name FROM itf_knotenzeit")}
        cls.soll = {}
        for a, b, r1, r2 in con.execute("SELECT a, b, t_soll_r1, t_soll_r2 FROM itf_ergebnis"):
            cls.soll[(a, b)] = r1
            cls.soll[(b, a)] = r2
        con.close()

    def test_halte_lueckenlos_und_gezaehlt(self):
        falsch = [z for z, h in self.halte.items()
                  if [x["folge"] for x in h] != list(range(len(h))) or self.zug[z]["halte"] != len(h)]
        self.assertFalse(falsch, verstoesse(falsch))

    def test_zugzeile_passt_zu_den_halten(self):
        falsch = []
        for z, h in self.halte.items():
            zug = self.zug[z]
            if (h[0]["station"], h[-1]["station"]) != (zug["von"], zug["nach"]):
                falsch.append((z, "von/nach"))
            if (h[0]["ab"], h[-1]["an"]) != (zug["abfahrt"], zug["ankunft"]):
                falsch.append((z, "abfahrt/ankunft"))
            if zug["dauer"] != zug["ankunft"] - zug["abfahrt"]:
                falsch.append((z, "dauer"))
        self.assertFalse(falsch, verstoesse(falsch))

    def test_abfahrten_im_betriebsfenster(self):
        # src/13_build_fahrplan.py: Abfahrt am Startbahnhof zwischen 5 und 23 Uhr
        falsch = [(z, zug["abfahrt"]) for z, zug in self.zug.items() if not 5 * 60 <= zug["abfahrt"] <= 23 * 60]
        self.assertFalse(falsch, verstoesse(falsch))

    def test_uebergang_an_durchfahrenen_vollknoten(self):
        # src/lib/fahrplan2.py: 4 ≤ Abfahrt − Ankunft < 34 an Zwischenknoten
        falsch = [(z, x["station"], x["an"], x["ab"]) for z, h in self.halte.items() for x in h[1:-1]
                  if x["station"] in self.knoten and not 4 <= x["ab"] - x["an"] < 34]
        self.assertFalse(falsch, verstoesse(falsch))

    def test_knotenabschnitt_ist_sollzeit_modulo_30(self):
        """test_fahrplan.py verlangt „nicht unter Soll"; hier zusätzlich: Soll oder Soll + n·30.

        Alles andere hieße, der Zug käme außerhalb jeder Taktlage am nächsten Knoten an.
        """
        falsch = []
        for z, h in self.halte.items():
            k = [x for x in h if x["station"] in self.knoten]
            for p, q in zip(k, k[1:]):
                soll = self.soll.get((p["station"], q["station"]))
                if soll is not None and (q["an"] - p["ab"] - soll) % 30:
                    falsch.append((z, p["station"], q["station"], q["an"] - p["ab"], soll))
        self.assertFalse(falsch, verstoesse(falsch))


if __name__ == "__main__":
    unittest.main()
