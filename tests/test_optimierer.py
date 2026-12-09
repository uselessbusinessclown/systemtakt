"""Der exakte Optimierer (src/lib/pesp_sym.py) an Netzen mit bekannter Lösung.

Braucht SciPy; ohne wird der Test übersprungen.
"""
import sys
import unittest

from _daten import ROOT

sys.path.insert(0, str(ROOT / "src" / "lib"))
try:
    import pesp_sym
except ImportError:  # scipy fehlt
    pesp_sym = None


def kante(a, b, t, w=1.0):
    return (a, b, t, t, w, 0.0, w, 0.0)


@unittest.skipIf(pesp_sym is None, "SciPy nicht installiert")
class Optimierer(unittest.TestCase):
    def loesen(self, rows, anker="A"):
        r = pesp_sym.solve(rows, anchor=anker, time_limit=30)
        self.assertIsNotNone(r)
        self.assertTrue(r["optimal"])
        self.pruefe_taktbedingung(r)
        return r

    def pruefe_taktbedingung(self, r):
        phi, off = r["phi"], r["offsets"]
        for a, b, t, r1, r2, *_ in r["kanten"]:
            self.assertGreaterEqual(min(r1, r2), t)
            self.assertEqual(((phi[b] - off[b]["a1"]) - (phi[a] + off[a]["d1"]) - r1) % 30, 0)
            self.assertEqual(((phi[a] - off[a]["a2"]) - (phi[b] + off[b]["d2"]) - r2) % 30, 0)
        for o in off.values():
            self.assertTrue(all(2 <= v <= 5 for v in o.values()), o)

    def test_einzelkante_ohne_zuschlag(self):
        """Hin und zurück schließen zum Kreis: 2·T + (a1_b + d1_a + a2_a + d2_b) ≡ 0 (mod 30),
        mit Fenstern von je 2 bis 5 Minuten. Für T = 37 reicht die Fenstersumme 16."""
        r = self.loesen([kante("A", "B", 37)])
        self.assertEqual(r["phi"]["A"], 0)
        (_, _, _, _, _, p1, p2, *_), = r["kanten"]
        self.assertEqual((p1, p2), (0, 0))
        self.assertEqual(r["reserve_pct"], 0)

    def test_einzelkante_mit_kleinstem_zuschlag(self):
        """Für T = 64 bräuchte es die Fenstersumme 22, erlaubt sind höchstens 20:
        zwei Minuten Zuschlag sind der kleinste Ausweg."""
        r = self.loesen([kante("A", "B", 64)])
        (_, _, _, _, _, p1, p2, *_), = r["kanten"]
        self.assertEqual(p1 + p2, 2)

    def test_dreieck_bleibt_taktkonform(self):
        r = self.loesen([kante("A", "B", 31), kante("B", "C", 31), kante("A", "C", 31)])
        self.assertGreater(r["kosten"], 0)

    def test_anker_verschiebt_nur(self):
        """Welcher Bahnhof auf :00 liegt, ändert den Zielfunktionswert nicht (Ergebnis 3)."""
        rows = [kante("A", "B", 31), kante("B", "C", 44), kante("A", "C", 58), kante("C", "D", 27)]
        self.assertEqual(len({self.loesen(rows, a)["kosten"] for a in "ABCD"}), 1)


if __name__ == "__main__":
    unittest.main()
