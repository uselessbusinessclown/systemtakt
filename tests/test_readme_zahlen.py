"""Die Kennzahlen im README stimmen mit der Datenbank überein.

Wie leicht eine Zahl im Text stehen bleibt, während der Plan sich ändert, zeigte der
Wechsel auf den neuen Knotenplan K20: Die 6,6 % Reserve standen im README, als die
Datenbank längst 8,1 % hielt. Diese Tests lesen die Zahl aus dem README und vergleichen.
"""
import re
import unittest

from _daten import ROOT, verbinden

README = (ROOT / "README.md").read_text(encoding="utf-8")


def ganzzahl(muster):
    m = re.search(muster, README)
    if not m:
        raise AssertionError(f"Muster nicht im README: {muster}")
    return int(m.group(1).replace(".", ""))


class ReadmeZahlen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = verbinden()

    @classmethod
    def tearDownClass(cls):
        cls.con.close()

    def wert(self, sql):
        return self.con.execute(sql).fetchone()[0]

    def test_datenbank(self):
        self.assertEqual(ganzzahl(r"\*\*Datenbank\*\* \| ([\d.]+) Bahnhöfe"), self.wert("SELECT COUNT(*) FROM station"))
        self.assertEqual(ganzzahl(r"Bahnhöfe \((\d+) in Deutschland\)"),
                         self.wert("SELECT COUNT(*) FROM station WHERE land_iso = 'DE'"))
        self.assertEqual(ganzzahl(r"([\d.]+) Zugtrassen"), self.wert("SELECT COUNT(*) FROM trip"))
        self.assertEqual(ganzzahl(r"([\d.]+) Halte, [\d.]+ Streckenkanten"), self.wert("SELECT COUNT(*) FROM stop_time"))
        self.assertEqual(ganzzahl(r"([\d.]+) Streckenkanten"), self.wert("SELECT COUNT(*) FROM kante"))

    def test_knotenplan(self):
        self.assertEqual(ganzzahl(r"\*\*Knotenplan\*\* \| (\d+) Vollknoten"),
                         self.wert("SELECT COUNT(*) FROM itf_knotenzeit"))
        self.assertEqual(ganzzahl(r"(\d+) Netzkanten"), self.wert("SELECT COUNT(*) FROM itf_ergebnis"))

    def test_fahrplan(self):
        self.assertEqual(ganzzahl(r"\*\*Fahrplan\*\* \| ([\d.]+) Züge"), self.wert("SELECT COUNT(*) FROM fahrplan_zug"))
        self.assertEqual(ganzzahl(r"Züge und ([\d.]+) Halte"), self.wert("SELECT COUNT(*) FROM fahrplan_halt"))
        self.assertEqual(ganzzahl(r"(\d+) Linienrichtungen"),
                         self.wert("SELECT COUNT(DISTINCT linie || '/' || richtung) FROM fahrplan_zug"))
        self.assertEqual(ganzzahl(r"Linienrichtungen, (\d+) Bahnhöfe"),
                         self.wert("SELECT COUNT(DISTINCT station) FROM fahrplan_halt"))

    def test_mittlere_reserve_ergebnis_1(self):
        """Ergebnis 1: mittlere Fahrzeitreserve, gewichtet über beide Richtungen jeder Kante."""
        ws = wr = 0.0
        for q1, q2, w in self.con.execute("SELECT reserve_r1, reserve_r2, gewicht FROM itf_ergebnis"):
            ws += 2 * w
            wr += w * (q1 + q2)
        m = re.search(r"mittlere Fahrzeitreserve bei \*\*([\d,]+) %\*\*", README)
        self.assertIsNotNone(m, "Ergebnis 1 nicht im README gefunden")
        self.assertEqual(float(m.group(1).replace(",", ".")), round(wr / ws, 1))


if __name__ == "__main__":
    unittest.main()
