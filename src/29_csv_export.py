"""Alle Tabellen von data/bahn.db als data/csv/<tabelle>.csv (UTF-8 mit BOM, Semikolon, CRLF — Excel-tauglich)."""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__))
# paths.py liegt in src/lib — erreichbar sowohl aus src/ als auch aus src/lib und src/legacy
sys.path[:0] = [os.path.join(_HERE, 'lib'), os.path.join(os.path.dirname(_HERE), 'lib')]
from paths import ROOT, DATA, OUT, DB, GTFS  # noqa: E402,F401
import sqlite3, csv

ZIEL = os.path.join(DATA, 'csv')
os.makedirs(ZIEL, exist_ok=True)
con = sqlite3.connect(DB)
tabellen = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
for t in tabellen:
    cur = con.execute(f'SELECT * FROM "{t}"')
    with open(os.path.join(ZIEL, f"{t}.csv"), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow([d[0] for d in cur.description]); w.writerows(cur)
con.close()
veraltet = sorted(set(f[:-4] for f in os.listdir(ZIEL) if f.endswith('.csv')) - set(tabellen))
print(f"{len(tabellen)} Tabellen nach {os.path.relpath(ZIEL, ROOT)}/ geschrieben"
      + (f"; ohne Tabelle in der Datenbank: {', '.join(veraltet)}" if veraltet else ''))
