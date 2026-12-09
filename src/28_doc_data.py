"""Eingabedatei des Dokumentgenerators -> src/web/doc_data.json (liest src/web/makedoc.js).

Jeder Schlüssel ist eine Tabelle der Studie. Die Abfragen lesen nur aus data/bahn.db, die
Datei ist also ein reines Abbild der Datenbank und gehört nicht ins Repository.
"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__))
# paths.py liegt in src/lib — erreichbar sowohl aus src/ als auch aus src/lib und src/legacy
sys.path[:0] = [os.path.join(_HERE, 'lib'), os.path.join(os.path.dirname(_HERE), 'lib')]
from paths import ROOT, DATA, OUT, DB, GTFS  # noqa: E402,F401
import sqlite3, json

ICE_ZEILEN = 26   # Tabelle 13: die ICE-Linien bis Rang 26 nach Fahrten je Richtung
IC_ZEILEN = 24    # Tabelle 14: die IC/EC-Linien bis Rang 24

con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
def q(sql, *args): return [dict(r) for r in con.execute(sql, args)]

RES_KLASSEN = """CASE WHEN r<=7 THEN 'Reserve 0–7 % (Sollband)'
  WHEN r<=14 THEN 'Reserve 7–14 % (vertretbar)'
  WHEN r<=25 THEN 'Reserve 14–25 % (Zusatzhalt möglich)'
  ELSE 'Reserve über 25 % (Knoten prüfen)' END"""

D = {
 'kat': q("""SELECT kategorie, ROUND(SUM(verkehrstage)/31.0,1) AS t, COUNT(*) AS n
             FROM trip_summary GROUP BY kategorie ORDER BY t DESC"""),
 'laender': q("""SELECT s.land, COUNT(*) AS n FROM bahnhof_bedienung b JOIN station s USING(station_id)
                 GROUP BY s.land ORDER BY n DESC LIMIT 8"""),
 'takt': q("""SELECT takt_bewertung, COUNT(*) AS n, ROUND(SUM(abfahrten_tag)) AS f
              FROM ist_takt GROUP BY takt_bewertung ORDER BY n DESC"""),
 'bhf': q("""SELECT rang, name, bundesland, ROUND(halte_tag,2) AS halte_tag, ROUND(halte_ice,2) AS halte_ice,
             ROUND(halte_sprinter,2) AS halte_sprinter, ROUND(halte_ic,2) AS halte_ic, linien
             FROM bahnhof_bedienung ORDER BY rang"""),
 'knoten': q("""SELECT name, knotenzeit, ankunft, abfahrt, grad, gewicht
                FROM itf_knotenzeit ORDER BY gewicht DESC"""),
 'resklassen': q(f"""WITH r AS (SELECT reserve_r1 AS r, gewicht FROM itf_ergebnis
                                UNION ALL SELECT reserve_r2, gewicht FROM itf_ergebnis)
                    SELECT {RES_KLASSEN} AS k, COUNT(*) AS n, ROUND(SUM(gewicht)) AS g,
                      ROUND(100.0*SUM(gewicht)/(SELECT SUM(gewicht) FROM r),1) AS p
                    FROM r GROUP BY k ORDER BY k"""),
 'kanten': q("""SELECT a, b, t_basis AS t_technisch, t_soll_r1, t_soll_r2, reserve_r1, reserve_r2,
                f_sprinter, f_ice, f_ic FROM itf_ergebnis ORDER BY gewicht DESC LIMIT 30"""),
 'taktvar': q("SELECT * FROM takt_varianten ORDER BY variante"),
 'reserve': q("""SELECT a, b, t_basis AS t_technisch, t_soll_r1, t_soll_r2, reserve_r1, reserve_r2, gewicht
                 FROM itf_ergebnis WHERE MAX(reserve_r1,reserve_r2)>25 ORDER BY gewicht DESC"""),
 'sprkorr': q("SELECT * FROM ziel_sprinter ORDER BY korridor"),
 'sprinter': q("SELECT * FROM sprinter_soll ORDER BY korridor"),
 'ueberhol': q("SELECT * FROM sprinter_ueberholung ORDER BY zeitgewinn DESC"),
 'ice': q("SELECT * FROM ziel_linie WHERE ebene='Ebene 2 – ICE' ORDER BY rowid LIMIT ?", ICE_ZEILEN),
 'ic': q("SELECT * FROM ziel_linie WHERE ebene='Ebene 3 – IC/EC' ORDER BY rowid LIMIT ?", IC_ZEILEN),
 'kapa': q("SELECT * FROM knoten_kapazitaet ORDER BY zuege_je_knotenfenster DESC"),
 'leistung': q("SELECT * FROM betriebsleistung ORDER BY rowid"),
 'ffmbel': q("SELECT * FROM ffm_belegung ORDER BY rowid"),
 'ffmvar': q("SELECT * FROM ffm_varianten ORDER BY rowid"),
 'ffmlin': q("""SELECT * FROM ffm_linien WHERE verlust<>'beide Bahnhöfe' ORDER BY fahrten_tag DESC"""),
 'knotenzahl': q("SELECT * FROM knotenzahl ORDER BY vollknoten, variante DESC"),
 'fahrplan': q("""SELECT kategorie, COUNT(*) AS zuege, SUM(halte) AS halte, COUNT(DISTINCT linie) AS linien
                  FROM fahrplan_zug GROUP BY kategorie ORDER BY kategorie"""),
 'zentral': q("SELECT * FROM zentralitaet ORDER BY rang_zentralitaet LIMIT 15"),
 'zentrier': q("SELECT * FROM zentrierung ORDER BY gewinn_knoten DESC"),
}
con.close()
leer = [k for k, v in D.items() if not v]
if leer: raise SystemExit(f"leere Tabellen für doc_data.json: {leer}")
ziel = os.path.join(ROOT, 'src', 'web', 'doc_data.json')
json.dump(D, open(ziel, 'w'), ensure_ascii=False, indent=1)
print(f"{os.path.relpath(ziel, ROOT)}: {len(D)} Tabellen, {sum(len(v) for v in D.values())} Zeilen")
