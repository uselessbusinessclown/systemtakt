"""Der Knotenplan (itf_knotenzeit, itf_ergebnis) erfüllt die Nebenbedingungen des Modells.

Das sind die Bedingungen aus src/lib/pesp_sym.py, hier unabhängig vom Optimierer an der
gespeicherten Lösung nachgerechnet. Neubaufreiheit und Basiszeit gegen heute prüft
test_fahrplan.py.
"""
import collections
import unittest

from _daten import verbinden, verstoesse, zeilen


class Knotenplan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        con = verbinden()
        cls.knoten = {k["name"]: k for k in zeilen(con, "SELECT * FROM itf_knotenzeit")}
        cls.kanten = zeilen(con, "SELECT * FROM itf_ergebnis")
        con.close()

    def test_anker_berlin_auf_null(self):
        self.assertEqual(self.knoten["Berlin Hbf"]["knotenminute"], 0)

    def test_knotenminuten_im_halbstundentakt(self):
        falsch = [(n, k["knotenminute"]) for n, k in self.knoten.items() if not 0 <= k["knotenminute"] < 30]
        self.assertFalse(falsch, verstoesse(falsch))

    def test_fenster_wie_im_modell(self):
        # pesp_sym.solve: off_lo=2, off_hi=5 je Ankunft und Abfahrt und Richtung
        falsch = [(n, [k[o] for o in ("off_a1", "off_d1", "off_a2", "off_d2")]) for n, k in self.knoten.items()
                  if not all(2 <= k[o] <= 5 for o in ("off_a1", "off_d1", "off_a2", "off_d2"))]
        self.assertFalse(falsch, verstoesse(falsch))

    def test_kanten_verbinden_nur_vollknoten_und_je_einmal(self):
        falsch = [(k["a"], k["b"]) for k in self.kanten
                  if k["a"] not in self.knoten or k["b"] not in self.knoten or k["a"] == k["b"]]
        self.assertFalse(falsch, verstoesse(falsch))
        doppelt = [tuple(p) for p, n in collections.Counter(
            frozenset((k["a"], k["b"])) for k in self.kanten).items() if n > 1]
        self.assertFalse(doppelt, verstoesse(doppelt))

    def test_netz_zusammenhaengend(self):
        nachbarn = collections.defaultdict(set)
        for k in self.kanten:
            nachbarn[k["a"]].add(k["b"])
            nachbarn[k["b"]].add(k["a"])
        gesehen, offen = set(), ["Berlin Hbf"]
        while offen:
            n = offen.pop()
            if n not in gesehen:
                gesehen.add(n)
                offen.extend(nachbarn[n] - gesehen)
        self.assertEqual(sorted(set(self.knoten) - gesehen), [])

    def test_reserve_passt_zum_zuschlag(self):
        falsch = []
        for k in self.kanten:
            for r in ("r1", "r2"):
                q = 100 * k[f"zuschlag_{r}"] / k["t_basis"]
                if abs(k[f"reserve_{r}"] - q) > 0.051:
                    falsch.append((k["a"], k["b"], r, k[f"reserve_{r}"], round(q, 2)))
        self.assertFalse(falsch, verstoesse(falsch))

    def test_taktbedingung_in_beiden_richtungen(self):
        """Abfahrt in a plus Soll-Fahrzeit trifft das Ankunftsfenster in b, modulo 30.

        Richtung 1 (a→b): (φb − a1b) − (φa + d1a) ≡ t_soll_r1
        Richtung 2 (b→a): (φa − a2a) − (φb + d2b) ≡ t_soll_r2
        Genau das galt in den Fassungen 1 bis 3 nur in einer Richtung (CHANGELOG).
        """
        falsch = []
        for k in self.kanten:
            a, b = self.knoten[k["a"]], self.knoten[k["b"]]
            if ((b["knotenminute"] - b["off_a1"]) - (a["knotenminute"] + a["off_d1"]) - k["t_soll_r1"]) % 30:
                falsch.append((k["a"], k["b"], "Ri1", k["t_soll_r1"]))
            if ((a["knotenminute"] - a["off_a2"]) - (b["knotenminute"] + b["off_d2"]) - k["t_soll_r2"]) % 30:
                falsch.append((k["b"], k["a"], "Ri2", k["t_soll_r2"]))
        self.assertFalse(falsch, verstoesse(falsch))

    def test_massnahme_folgt_der_reservegrenze(self):
        # src/12b_knotenplan.py: über 14 % Reserve wird Überschussreserve ausgewiesen
        falsch = []
        for k in self.kanten:
            q = max(k["reserve_r1"], k["reserve_r2"])
            erwartet = "taktkonform" if q <= 14 else "Überschussreserve"
            if not k["massnahme"].startswith(erwartet):
                falsch.append((k["a"], k["b"], q, k["massnahme"]))
        self.assertFalse(falsch, verstoesse(falsch))


if __name__ == "__main__":
    unittest.main()
