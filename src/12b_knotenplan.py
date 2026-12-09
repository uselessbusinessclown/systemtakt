"""Übernimmt die finale Lösung (K20) in die Datenbank: itf_knotenzeit, itf_ergebnis, knotenzahl.

Bis hierhin lag die Lösung nur als data/pesp_sym_K20.json vor; die beiden Tabellen, aus
denen Fahrplan, Kursbuch und Studie lesen, wurden von keinem aktiven Skript geschrieben.
Schema und Werte entsprechen der Fassung 4 (richtungsgetrennte Soll-Zeiten und Fenster).
"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__))
# paths.py liegt in src/lib — erreichbar sowohl aus src/ als auch aus src/lib und src/legacy
sys.path[:0] = [os.path.join(_HERE, 'lib'), os.path.join(os.path.dirname(_HERE), 'lib')]
from paths import ROOT, DATA, OUT, DB, GTFS  # noqa: E402,F401
import sqlite3, json, collections

GRENZE = 14   # ab dieser Reserve (in %) wird eine Kante als Überschussreserve ausgewiesen

con = sqlite3.connect(DB); cur = con.cursor()
R = json.load(open(os.path.join(DATA, 'pesp_sym_K20.json')))
name2id = dict(cur.execute("SELECT name,station_id FROM station"))

# --- Knotenzeiten. Anker Berlin = :00; 19_ist_takt.py legt die Minuten noch einmal so.
PHI = R['phi']; OFF = R['offsets']
b0 = PHI.get('Berlin Hbf', 0)
deg = collections.Counter(); gw = collections.Counter()
for k in R['kanten']:
    deg[k[0]] += 1; deg[k[1]] += 1; gw[k[0]] += k[9]; gw[k[1]] += k[9]
kz = []
for n in sorted(PHI):
    m = (PHI[n] - b0) % 30; o = OFF[n]
    kz.append((name2id[n], n, m, f":{m:02d} / :{(m+30)%60:02d}",
               f"Ri1 :{(m-o['a1'])%60:02d} · Ri2 :{(m-o['a2'])%60:02d}",
               f"Ri1 :{(m+o['d1'])%60:02d} · Ri2 :{(m+o['d2'])%60:02d}",
               round(gw[n], 1), deg[n], o['a1'], o['d1'], o['a2'], o['d2']))

# --- Soll-Fahrzeiten je Kante; t_soll_r1 gilt a→b, t_soll_r2 b→a
erg = []
for a, b, t, r1, r2, p1, p2, q1, q2, w, fs, fi, fc in R['kanten']:
    q = max(q1, q2)
    mass = 'taktkonform' if q <= GRENZE else f"Überschussreserve bis {q:.0f} %"
    erg.append((a, b, t, r1, r2, p1, p2, q1, q2, w, fs, fi, fc, mass))

cur.executescript("""DROP TABLE IF EXISTS itf_knotenzeit; DROP TABLE IF EXISTS itf_ergebnis;
CREATE TABLE itf_knotenzeit(station_id TEXT PRIMARY KEY, name TEXT, knotenminute INT, knotenzeit TEXT,
 ankunft TEXT, abfahrt TEXT, gewicht REAL, grad INT, off_a1 INT, off_d1 INT, off_a2 INT, off_d2 INT);
CREATE TABLE itf_ergebnis(a TEXT,b TEXT,t_basis INT,t_soll_r1 INT,t_soll_r2 INT,zuschlag_r1 INT,
 zuschlag_r2 INT,reserve_r1 REAL,reserve_r2 REAL,gewicht REAL,f_sprinter REAL,f_ice REAL,f_ic REAL,massnahme TEXT);""")
cur.executemany("INSERT INTO itf_knotenzeit VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", kz)
cur.executemany("INSERT INTO itf_ergebnis VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", erg)

# --- Knotenzahl: Top-n-Mengen (11_knotenwahl.py) und kuratierte Mengen (11b)
KW = json.load(open(os.path.join(DATA, 'knotenwahl.json')))
KW2 = json.load(open(os.path.join(DATA, 'knotenwahl2.json')))
GEWAEHLT = 'K20 kuratiert'
kn = [(f"Top {n} nach Verkehr", int(n), v['kanten'], v['reserve'], v['sollband'], v['verlaengerung'], '')
      for n, v in sorted(KW.items(), key=lambda kv: int(kv[0]))]
for name, v in sorted(KW2.items(), key=lambda kv: (kv[0] != GEWAEHLT, len(kv[1]['knoten']))):
    kn.append((name, len(v['knoten']), len(v['kanten']), v['reserve'], v['sollband'], v['verl'],
               'gewählt – Grundlage des Fahrplans' if name == GEWAEHLT else 'geografisch ausgewogene Auswahl'))
cur.executescript("""DROP TABLE IF EXISTS knotenzahl;
CREATE TABLE knotenzahl(variante TEXT PRIMARY KEY, vollknoten INT, kanten INT, reserve_pct REAL,
 sollband_pct REAL, reisezeit_verlaengerung_min REAL, bemerkung TEXT);""")
cur.executemany("INSERT INTO knotenzahl VALUES(?,?,?,?,?,?,?)", kn)
con.commit()
print(f"Knotenplan übernommen: {len(kz)} Knoten, {len(erg)} Kanten, "
      f"{sum(1 for e in erg if e[-1] != 'taktkonform')} mit Überschussreserve; "
      f"Ø Reserve {R['reserve_pct']} %, Sollband {R['sollband_pct']} %"
      f"{'' if R.get('optimal') else ' (Zeitlimit, nicht bewiesen optimal)'}")
con.close()
