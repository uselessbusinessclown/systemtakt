"""Tabelle takt_varianten: der umgesetzte Plan (T1) gegen die Vergleichsrechnungen T2–T5.

T1 kommt aus data/pesp_sym_K20.json (12_optimize_final.py), T2/T3 aus data/neubaufrei.json
(23), T4/T5 aus data/pesp_acc3.json und pesp_acc6.json (24). Die neubaufreie Referenz für
T4 ist die exakte Basislösung aus data/zentrierung_exakt.json (25).
"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__))
# paths.py liegt in src/lib — erreichbar sowohl aus src/ als auch aus src/lib und src/legacy
sys.path[:0] = [os.path.join(_HERE, 'lib'), os.path.join(os.path.dirname(_HERE), 'lib')]
from paths import ROOT, DATA, OUT, DB, GTFS  # noqa: E402,F401
import sqlite3, json

def lade(name): return json.load(open(os.path.join(DATA, name)))
def de(x, nachkomma=1): return f"{x:.{nachkomma}f}".replace('.', ',')
def verfahren(r):
    return 'exakt (MILP, HiGHS, Optimalität bewiesen)' if r.get('optimal') else 'exakt (MILP, HiGHS, Zeitlimit erreicht)'
def max_zuschlag(r):
    if 'max_zuschlag' in r: return r['max_zuschlag']
    return max(max(k[5], k[6]) for k in r['kanten'])

T1 = lade('pesp_sym_K20.json'); NF = lade('neubaufrei.json')
A3 = lade('pesp_acc3.json'); A6 = lade('pesp_acc6.json')
N1 = lade('zentrierung_exakt.json')['basis']
VGL = ('(gerechnet auf dem 64-Knoten-Netz und nur für eine Richtung; dient dem Vergleich der '
       'Raster- bzw. Ausbauwirkung, nicht als Fahrplangrundlage)')
EIN = 'nur eine Richtung modelliert'
besser = round(100 * (1 - A3['kosten_je_gewicht'] / N1['kosten_je_gewicht']))
rows = [
 ('T1 – neubaufrei', f"Keine Kante darf schneller werden als heute; {len(T1['phi'])} Vollknoten; Knotenbindung in "
  'beiden Fahrtrichtungen mit Ankunfts- und Abfahrtsfenstern', verfahren(T1), 'frei, 1-Minuten-Schritte', 'nein', 0,
  T1['kosten'], T1['kosten_je_gewicht'], T1['sollband_pct'], T1['reserve_pct'], max_zuschlag(T1),
  'Empfohlen und umgesetzt. Grundlage des vollständigen Fahrplans in beiden Kursbuchbänden.',
  len(T1['phi']), 'beide Richtungen gebunden'),
 ('T2 – Raster :00/:15', 'Alle Knoten liegen entweder auf :00/:30 oder auf :15/:45 (Voll-/Halbknotenschema)',
  'heuristisch', 'nur :00 und :15', 'nein', NF['N2']['beschl'],
  NF['N2']['kosten'], NF['N2']['kosten_je_gewicht'], NF['N2']['sollband_pct'], NF['N2']['reserve_pct'],
  NF['N2']['max_zuschlag'],
  f"Nicht darstellbar. Mittlere Reserve {NF['N2']['reserve_pct']:.0f} % – der Fahrplan würde ein Drittel Zeit verschenken. {VGL}",
  64, EIN),
 ('T3 – 5-Minuten-Raster', 'Knotenminuten nur in Fünferschritten', 'heuristisch', '0,5,10,15,20,25', 'nein',
  NF['N3']['beschl'], NF['N3']['kosten'], NF['N3']['kosten_je_gewicht'], NF['N3']['sollband_pct'],
  NF['N3']['reserve_pct'], NF['N3']['max_zuschlag'],
  f"Nicht empfehlenswert. Mittlere Reserve {de(NF['N3']['reserve_pct'])} % – doppelt so viel wie nötig. {VGL}",
  64, EIN),
 ('T4 – mit Beschleunigung', 'Zum Vergleich: Kanten dürfen bis zu 3 Minuten unter die heutige Bestzeit beschleunigt werden',
  verfahren(A3), 'frei, 1-Minuten-Schritte', 'ja, bis 3 min', A3['beschl'], A3['kosten'], A3['kosten_je_gewicht'],
  A3['sollband_pct'], A3['reserve_pct'], max_zuschlag(A3),
  f"Nur {besser} % besser als der neubaufreie Takt. Der Ausbaunutzen ist gering – "
  f"{de(N1['reserve_pct'] - A3['reserve_pct'])} Prozentpunkte weniger Reserve. {VGL}", 64, EIN),
 ('T5 – mit viel Beschleunigung', 'Zum Vergleich: Verkürzungen bis zu 6 Minuten erlaubt',
  verfahren(A6), 'frei, 1-Minuten-Schritte', 'ja, bis 6 min', A6['beschl'], A6['kosten'], A6['kosten_je_gewicht'],
  A6['sollband_pct'], A6['reserve_pct'], max_zuschlag(A6),
  f"Die Verdopplung des erlaubten Ausbaus bringt gegenüber T4 nur noch "
  f"{de(A3['reserve_pct'] - A6['reserve_pct'], 2)} Prozentpunkte. Der Ausbaunutzen ist erschöpft. {VGL}", 64, EIN),
]
con = sqlite3.connect(DB); cur = con.cursor()
cur.executescript("""DROP TABLE IF EXISTS takt_varianten;
CREATE TABLE takt_varianten(variante TEXT PRIMARY KEY, beschreibung TEXT, verfahren TEXT,
 knotenraster TEXT, beschleunigung_erlaubt TEXT, kanten_mit_beschleunigung INT,
 kosten REAL, kosten_je_gewicht REAL, sollband_pct REAL, mittlere_reserve_pct REAL,
 max_zuschlag_min INT, bewertung TEXT, vollknoten INT, richtungen TEXT);""")
cur.executemany("INSERT INTO takt_varianten VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
con.commit(); con.close()
for r in rows: print(f"  {r[0]:30s} {r[2][:40]:40s} je Gewicht {r[7]:7.3f}  Sollband {r[8]:5.1f} %  Ø Reserve {r[9]:5.2f} %")
