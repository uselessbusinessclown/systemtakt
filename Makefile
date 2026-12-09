# Systemtakt Fernverkehr — Reproduktionspfad
# Alle Skripte schreiben in data/bahn.db und lesen von dort.

PY := python3
SRC := src

.DEFAULT_GOAL := help
.PHONY: help all daten analyse optimierung vergleich fahrplan ausgaben pruefen test clean

## 0 — Übersicht der Ziele
help:
	@echo "Ziele:"
	@echo "  daten        Rohdaten laden und data/bahn.db aufbauen"
	@echo "  analyse      Netz- und Angebotsanalyse, ITF-Kanten, Zentralität"
	@echo "  optimierung  Knotenwahl und exakte Optimierung, Knotenplan übernehmen (~1,5 h)"
	@echo "  vergleich    Vergleichsrechnungen: Raster, Beschleunigung, Zentrierung, Frankfurt (~1,5 h)"
	@echo "  fahrplan     Zielliniennetz und Minutenplan zum Tagesfahrplan ausrollen"
	@echo "  ausgaben     PDFs, Word-Studie, Excel-Arbeitsmappe und CSV-Ausleitung erzeugen"
	@echo "  all          alles der Reihe nach"
	@echo "  pruefen      dieselben Prüfungen wie im CI (inklusive test)"
	@echo "  test         Regressionstests gegen data/bahn.db (SYSTEMTAKT_DB=… für eine andere)"
	@echo "  clean        Rohdaten und Zwischenstände entfernen"
	@echo
	@echo "Bekannte Lücken der Reproduktion: docs/07-bekannte-luecken.md"

all: daten analyse optimierung vergleich fahrplan ausgaben

## 1 — Rohdaten laden und Datenbank aufbauen
daten:
	curl -sSL -o /tmp/fv.zip https://download.gtfs.de/germany/fv_free/latest.zip
	mkdir -p data/gtfs_fv && unzip -o /tmp/fv.zip -d data/gtfs_fv
	curl -sSL -o /tmp/countries.geojson https://raw.githubusercontent.com/datasets/geo-countries/master/data/countries.geojson
	curl -sSL -o /tmp/bl.geojson https://raw.githubusercontent.com/isellsoap/deutschlandGeoJSON/main/2_bundeslaender/1_sehr_hoch.geo.json
	$(PY) $(SRC)/01_build_db.py
	$(PY) $(SRC)/02_stations.py
	$(PY) $(SRC)/03_fix_names.py
	$(PY) $(SRC)/04_cities.py
	$(PY) $(SRC)/05_trip_summary.py
	$(PY) $(SRC)/06_classify_sprinter.py

## 2 — Netz- und Angebotsanalyse
#  22 rechnet auf der heutigen Bestzeit; 10 hebt danach t_min auf die Systemfahrzeit an.
analyse:
	$(PY) $(SRC)/07_analysis.py
	$(PY) $(SRC)/09_itf_edges.py
	$(PY) $(SRC)/22_zentralitaet.py
	$(PY) $(SRC)/10_systemfahrzeiten.py

## 3 — Knotenwahl und exakte Optimierung (dauert ~1,5 h)
#  12b schreibt die Lösung K20 nach itf_knotenzeit und itf_ergebnis; alles Weitere liest dort.
optimierung:
	$(PY) $(SRC)/11_knotenwahl.py
	$(PY) $(SRC)/11b_knotenwahl_kuratiert.py
	$(PY) $(SRC)/12_optimize_final.py
	$(PY) $(SRC)/12b_knotenplan.py

## 4 — Vergleichsrechnungen auf dem 64-Knoten-Netz (dauert ~1,5 h)
vergleich:
	$(PY) $(SRC)/23_vergleich_raster.py
	$(PY) $(SRC)/24_vergleich_beschleunigung.py
	$(PY) $(SRC)/25_zentrierung_rechnen.py
	$(PY) $(SRC)/26_frankfurt_rechnen.py
	$(PY) $(SRC)/27_takt_varianten.py

## 5 — Zielliniennetz und Fahrplan
#  08 braucht die Knotenminuten (itf_knotenzeit), 19–21 ebenso.
fahrplan:
	$(PY) $(SRC)/08_ziel_liniennetz.py
	$(PY) $(SRC)/19_ist_takt.py
	$(PY) $(SRC)/20_kapazitaet.py
	$(PY) $(SRC)/13_build_fahrplan.py
	$(PY) $(SRC)/21_sprinter_ueberholung.py

## 6 — Ausgaben
ausgaben:
	$(PY) $(SRC)/17_frankfurt_varianten.py
	$(PY) $(SRC)/18_zentrierung.py
	$(PY) $(SRC)/14_pdf_kursbuch.py
	$(PY) $(SRC)/15_pdf_bahnhoefe.py
	$(PY) $(SRC)/16_build_xlsx.py
	$(PY) $(SRC)/28_doc_data.py
	cd $(SRC)/web && npm install --silent && node makedoc.js
	$(PY) $(SRC)/29_csv_export.py

## 7 — Dieselben Prüfungen, die der CI fährt
pruefen:
	$(PY) -m compileall -q $(SRC)
	$(PY) tools/check_bootstrap.py
	$(PY) tools/check_links.py
	$(PY) -m unittest discover -s tests
	@command -v ruff >/dev/null && ruff check $(SRC) tests || echo "ruff nicht installiert — übersprungen"

## Nur die Regressionstests (SYSTEMTAKT_DB=pfad/zur/bahn.db für eine andere Datenbank)
test:
	$(PY) -m unittest discover -s tests

clean:
	rm -rf data/gtfs_fv
	rm -f /tmp/fv.zip /tmp/countries.geojson /tmp/bl.geojson
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
