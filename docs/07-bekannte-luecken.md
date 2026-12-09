# Bekannte Lücken der Reproduktion

[`06-grenzen.md`](06-grenzen.md) benennt die **fachlichen** Grenzen: was die Untersuchung
inhaltlich nicht leistet. Dieses Blatt hält die **handwerklichen** Lücken fest — die
Stellen, an denen `make all` nicht durchlief oder nur deshalb durchlief, weil ein
Zwischenergebnis eingecheckt war.

Stand jetzt: Jede Tabelle in `data/bahn.db` (bis auf eine, siehe unten), jedes
Zwischenergebnis unter `data/` und jede Ausgabe hat einen Erzeuger im Makefile, und kein
aktives Skript liest mehr etwas, das nur `src/legacy/` herstellt. Geprüft ist das mit einem
Lauf aller Schritte ab `make analyse` in Makefile-Reihenfolge auf der mitgelieferten
Datenbank; `make daten` braucht die GTFS-Rohdaten aus dem Netz und ist dabei nicht
mitgelaufen.

---

## Offen

### Die Frankfurter Varianten sind nicht ziffergenau nachzurechnen

`src/26_frankfurt_rechnen.py` (vormals `legacy/variant.py`) löst die Varianten V0–V2
heuristisch, mit simuliertem Ausglühen und festem Startwert. Mit dem Code im Repository
trifft V0 die eingecheckte `data/varianten.json` (13 934,3 gegen 13 934,8), V1 und V2 nicht:

| Variante | eingecheckt | 240 Läufe (Vorgabe) | 1 500 Läufe |
|---|---|---|---|
| V1 (Sprinter am Flughafen) | 20 907,6 | 21 633,1 | 19 734,1 |
| V2 (alles am Flughafen) | 15 979,2 | 17 542,7 | 16 727,1 |

Die eingecheckten Werte stammen also aus einer anderen Fassung des Skripts oder einem
anderen Startwert. Am Befund ändert das nichts — der Status quo bleibt in jedem Lauf die
beste Variante —, wohl aber an den Prozentzahlen. `17_frankfurt_varianten.py` leitet seine
Bewertungstexte („Taktqualität 43 % schlechter“) deshalb jetzt aus den Zahlen ab, statt sie
fest zu verdrahten. Eine exakte Lösung mit `lib/pesp.py` würde die Streuung beseitigen.

### Die finale Lösung K20 lässt sich aus dem Code nicht wieder herstellen

Das ist die gewichtigste offene Lücke. `data/pesp_sym_K20.json`, aus dem Knotenplan,
Fahrplan und Kursbuch abgeleitet sind, wurde auf Kantenzeiten gerechnet, die
`lib/knotenwahl.py` heute nicht liefert. 64 der 68 Kanten stimmen, vier nicht:

| Kante | in der Lösung | aus dem Code |
|---|---|---|
| Berlin Hbf – Erfurt Hbf | 97 | 104 |
| Erfurt Hbf – Leipzig Hbf | 39 | 42 |
| Dortmund Hbf – Münster(Westf)Hbf | 34 | 30 |
| Berlin Hbf – Nürnberg Hbf | 163 | 164 |

Dieselbe Funktion liefert für die kuratierten Mengen in `knotenwahl2.json` exakt die
eingecheckten Zeiten; die Abweichung muss also aus einem Zwischenstand stammen, der nicht im
Repository liegt. Auf den Kantenzeiten des Codes findet HiGHS in 60 Minuten eine Lösung
mit Zielfunktion 29 384,9 und beweist sie bis auf die eingestellte Lücke von 0,4 % als
optimal (Ø Reserve 8,36 %, Sollband 52,0 %). Die eingecheckte hat 26 848,8 (6,61 %, 54,4 %)
— auf einem anderen Problem. Mit dem 900-s-Limit von `12_optimize_final.py` endeten zwei
Neuläufe unter Last bei 26 913,4 und 29 384,9.

`12_optimize_final.py` ersetzt eine vorhandene `data/pesp_sym_K20.json` deshalb nur noch
durch eine bessere Lösung desselben Problems; gehört die vorhandene zu anderen
Kantenzeiten, bleibt sie stehen und der Lauf meldet das. So liefert `make all` den
mitgelieferten Plan. Wer den Plan aus dem Code neu ableiten will, löscht die Datei vorher —
dann ändern sich Knotenplan, Fahrplan und alle Dokumente.

Die übrigen exakten Läufe kamen trotz Zeitlimit identisch heraus: Knotenzahl-Studie,
kuratierte Mengen, Beschleunigungsvergleich und alle acht Zentrierungsläufe (bis auf eine
Rundung in der letzten Stelle eines Knotengewichts: Hannover 753,5 statt 753,6).

Die Tabelle `takt_varianten` wies T1 bisher als „Optimalität bewiesen“ aus, obwohl die
Lösung K20 am Zeitlimit endet. `27_takt_varianten.py` schreibt jetzt, was der Löser
meldet. Ebenso korrigiert: der größte Zuschlag von T1 stand auf 29 Minuten — der Wert der
Fassung 3; in der Lösung K20 sind es 26.

### Zwei Taktlagen hängen an der Gleitkommarundung

`19_ist_takt.py` wertet eine Linie an einem Knoten nur aus, wenn sie dort mindestens eine
Abfahrt je Tag hat (`tot<1.0` scheidet aus). Bei rund 40 Lagen ist es genau eine Abfahrt,
als Summe von Monatsanteilen gerechnet; ob die Summe dann 1,0 oder 0,999… ergibt, hängt von
der Reihenfolge der Additionen ab. Der Neulauf ergibt 474 statt 472 Lagen (ICE 11 in
Stuttgart, ICE 12 in Hannover). Mit gerundetem Vergleich kämen alle diese Lagen hinein,
das wären 513 — eine fachliche Entscheidung, die hier nicht getroffen ist.

### Datenbank, Studie und Arbeitsmappe waren nicht auf einem Stand

Ein voller Neulauf ab `make analyse` reproduziert 32 der 36 Tabellen Zeile für Zeile, beide
PDF-Bände textgleich und alle 36 CSV-Dateien byteidentisch. Die Abweichungen:

* `takt_varianten` — die zwei Korrekturen oben;
* `ist_takt` — die zwei Lagen oben;
* `zentrierung` — die Rundung oben;
* `ziel_linie` — die Spalte `knotenfolge` stammte noch aus Fassung 3 und nannte Knoten wie
  Basel SBB, die keine Vollknoten mehr sind. Alle anderen Spalten sind identisch.

Die mitgelieferten Dokumente sind älter als die Datenbank. In der Excel-Arbeitsmappe
stehen in „Takt heute“ und „Knotenkapazität“ noch die Fassung-3-Tabellen (875 Lagen,
64 Knoten). Zur Word-Studie siehe unten.

### Eine Tabelle ohne Erzeuger: `knoten_kante`

`knoten_kante` stammt aus Fassung 1, wird von keinem Skript geschrieben und von keinem
gelesen. Sie überlebt nur in der mitgelieferten Datenbank; ein Neuaufbau mit `make daten`
verliert sie, und die CSV-Ausleitung hat dann 35 statt 36 Dateien.

### Die mitgelieferte Word-Studie ist älter als die Datenbank

Mit `src/28_doc_data.py` läuft `makedoc.js` wieder. Das Ergebnis stimmt in 19 der 23
Tabellen mit `output/Systemtakt_Fernverkehr_Deutschland.docx` überein. Die übrigen vier —
Taktqualität (Tabelle 3), Taktvarianten (8), Sprinter-Fahrplanlagen (11) und Gleisbedarf
(15) — zeigen den neueren Stand der Datenbank. Der Fließtext steht fest in `makedoc.js`
und nennt teils noch die alten Zahlen (etwa „83 Prozent aller Abfahrten“ zu Tabelle 3).
Vor einem Neuerzeugen der Studie ist der Text an diesen vier Stellen nachzuziehen.

### Das Dashboard wird nirgends zusammengesetzt

`src/web/dashboard.html` (133 KB) ist eingecheckt. Die Bausteine `head.part`,
`style.part`, `body.part` und `script.part` ergeben aneinandergehängt nur 58 KB — der
Zusammenbau ist also mehr als eine Verkettung, und der Schritt, der ihn leistet, fehlt.
Bis er nachgereicht ist, ist `dashboard.html` von Hand zu pflegen und die `.part`-Dateien
sind Referenz, nicht Quelle.

### Vorsicht: `01_build_db.py` löscht die Datenbank ohne Rückfrage

Die erste Anweisung des Skripts lautet sinngemäß „falls `data/bahn.db` existiert, lösche
sie". Wer die Skripte der Reihe nach aufruft, um zu prüfen, ob sie anlaufen, verliert
dabei den gesamten mitgelieferten Datenbestand — die Rohdaten unter `data/gtfs_fv/` liegen
nicht im Repository, ein Wiederaufbau ist ohne `make daten` also nicht möglich.

Wiederherstellen lässt sich der Stand mit `git checkout -- data/bahn.db`.

### Kleinigkeiten

* **`/tmp` fest verdrahtet.** `src/02_stations.py` liest die Staats- und
  Bundeslandgrenzen aus `/tmp/countries.geojson` und `/tmp/bl.geojson` — genau dorthin lädt
  das Makefile sie. Unter Windows läuft das nicht.
* **`make clean` räumt nicht auf.** Entfernt werden nur `data/gtfs_fv` und die
  `__pycache__`-Verzeichnisse, nicht die heruntergeladenen GeoJSON-Dateien.
* **`data/pesp_final.json` wird von nichts mehr gebraucht.** Es ist die exakte Lösung der
  Fassung 3 und bleibt als Beleg liegen.
* **Die Lizenz nennt keinen Rechteinhaber.** In [`LICENSE`](../LICENSE) steht
  „Copyright (c) 2026" ohne Namen.
* **Keine Tests.** Geprüft wird im CI nur, dass alles übersetzt, keine Namen undefiniert
  sind, der Pfad-Bootstrap trägt und kein Verweis in der Dokumentation tot ist. Ob die
  Optimierung das Richtige rechnet, prüft niemand automatisch — dafür steht der
  Optimalitätsnachweis von HiGHS in [`02-methodik.md`](02-methodik.md).

---

## Erledigt: Die Pipeline baut den Knotenplan wieder selbst auf

`itf_ergebnis` und `itf_knotenzeit` wurden nur von `src/legacy/optimize.py` angelegt, und
dort im Schema der Fassung 3. `src/12b_knotenplan.py` schreibt beide jetzt aus
`data/pesp_sym_K20.json` im Schema der Fassung 4, dazu die Tabelle `knotenzahl`. Aus der
eingecheckten Lösung entstehen alle drei Tabellen Zeile für Zeile identisch mit der
mitgelieferten Datenbank.

## Erledigt: Alle Zwischenergebnisse haben einen Erzeuger im Makefile

| Datei / Tabelle | gelesen von | erzeugt jetzt von | Nachrechnung |
|---|---|---|---|
| `data/zentralitaet.json` | `18_zentrierung.py` | `22_zentralitaet.py` (neu) | identisch |
| `data/knotenwahl2.json` | `12_optimize_final.py` | `11b_knotenwahl_kuratiert.py` (vormals `legacy/run_kw2.py`) | identisch |
| `data/zentrierung_exakt.json` | `18_zentrierung.py` | `25_zentrierung_rechnen.py` (vormals `legacy/run_exakt2.py`) | identisch bis auf eine Rundung |
| `data/neubaufrei.json` | `takt_varianten` | `23_vergleich_raster.py` (vormals `legacy/run_neubaufrei.py`) | identisch |
| `data/pesp_acc3.json`, `pesp_acc6.json` | `takt_varianten` | `24_vergleich_beschleunigung.py` (vormals `legacy/run_acc.py`) | identisch |
| `data/varianten.json` | `17_frankfurt_varianten.py` | `26_frankfurt_rechnen.py` (vormals `legacy/variant.py`) | siehe oben |
| Tabelle `takt_varianten` | `16_build_xlsx.py`, Studie | `27_takt_varianten.py` (neu; vormals `legacy/apply_n1.py`) | bis auf die zwei Korrekturen oben identisch |
| `src/web/doc_data.json` | `makedoc.js` | `28_doc_data.py` (neu) | siehe Word-Studie |
| `data/csv/*.csv` | — | `29_csv_export.py` (neu) | alle 36 Dateien byteidentisch |

`25_zentrierung_rechnen.py` las seine Basislösung aus `data/pesp_N1.json`, das nicht im
Repository lag (erzeugt von `legacy/run_pesp.py`). Die Basis wird jetzt im Skript selbst
gerechnet und trifft die eingecheckten Werte (1,622 je Gewicht, 7,68 % Reserve).

Damit die Vergleiche auf der heutigen Bestzeit rechnen, wie sie es immer getan haben, behält
`itf_kante` diese jetzt in einer eigenen Spalte `t_best`; `t_min` hebt Schritt 10 weiterhin
auf die Systemfahrzeit an. Vorher hing es von der Reihenfolge der Aufrufe ab, welche der
beiden Zeiten ein Vergleich sah.

## Erledigt: Die Sprinterlinien hatten keinen Erzeuger

Die sieben Linien „ICE-Sprinter 1“ bis „7“ in `linie` und ihre Zeilen als Ebene 1 in
`ziel_linie` schrieb kein Skript im Repository. `07_analysis.py` baut `linie` neu auf, und
danach fehlten sie: Der Tagesfahrplan verlor alle 126 Sprinterzüge (1 574 statt 1 700 Züge),
und das Kursbuch alle sieben Sprinterlinien. `08_ziel_liniennetz.py` legt sie jetzt an — je
Korridor die schnellste Sprintertrasse zwischen seinen beiden Hauptstädten, Ziel
Zweistundentakt mit 9 Fahrten je Richtung. Das trifft alle sieben Laufwege, Fahrzeiten und
Entfernungen der mitgelieferten Datenbank; Fahrplan und Kursbuch kommen danach identisch
heraus. Damit die Linien nicht in die Knotenwahl oder die Systemfahrzeiten zurücklaufen,
lesen `lib/knotenwahl.py` und `10_systemfahrzeiten.py` sie nicht mit.

## Erledigt: Schritt 10 brach ab

`10_systemfahrzeiten.py` importierte `fahrplan` — ein Modul, das es nur unter
`src/legacy/` gibt und das außerdem die Spalte `t_soll` der Fassung 3 abfragt. `make
analyse` brach deshalb an dieser Stelle ab. Das Skript ist jetzt eigenständig und nimmt als
Knotenmenge die Endpunkte von `itf_kante`, wie es der Lauf getan hat, der die mitgelieferten
Basiszeiten erzeugt hat: Das Ergebnis ist mit allen 173 Kanten der Datenbank identisch.

## Erledigt: Reihenfolge der Stufen

`08_ziel_liniennetz.py`, `19_ist_takt.py` und `20_kapazitaet.py` standen in `make analyse`,
lesen aber die Knotenminuten aus `itf_knotenzeit`, die erst die Optimierung liefert. Sie
laufen jetzt in `make fahrplan`. `11_knotenwahl.py` bildete seine Rangfolge „Top n nach
Verkehr“ aus `itf_knotenzeit` — vor der Optimierung leer, danach nur noch 20 Knoten. Die
Rangfolge kommt jetzt aus den Kantengewichten in `itf_kante` und ergibt dieselben Mengen.

Zwei Schritte scheiterten auf einer frisch aufgebauten Datenbank: `08_ziel_liniennetz.py`
leerte `betriebsleistung`, bevor die Tabelle angelegt war, und `21_sprinter_ueberholung.py`
leerte `sprinter_soll`, das kein Skript je anlegte. Beide legen ihre Tabellen jetzt selbst an.

`makedoc.js` schrieb die Studie ins Arbeitsverzeichnis `src/web/` statt nach `output/`.

## Erledigt: die beiden Analyseschritte an der Spaltenumbenennung

`src/19_ist_takt.py` und `src/21_sprinter_ueberholung.py` fragten die Spalte `t_soll` ab,
die es seit Fassung 4 nicht mehr gibt, und brachen mit
`sqlite3.OperationalError: no such column: t_soll` ab.

Beide laufen wieder. Die offene fachliche Frage — welche der beiden Richtungszeiten gilt —
ist so entschieden: `t_soll_r1` gilt in der gespeicherten Orientierung a→b, `t_soll_r2` in
der Gegenrichtung, und der Laufweg wird richtungsrein aufsummiert. Das ist keine
Formalie: Bei 37 der 68 Kanten unterscheiden sich beide Zeiten, im Mittel um 3,6 und im
Höchstfall um 23 Minuten (Fulda–Karlsruhe: 153 gegen 130).

Dabei kam ein zweiter, schwerwiegenderer Fehler zutage. `19_ist_takt.py` dreht den
Knotenplan so, dass Berlin auf :00 liegt, und schrieb dabei die Ankunfts- und
Abfahrtsfenster pauschal mit ±3 Minuten neu. Das ist die Symmetrie der Fassung 3. Jeder
Lauf des Skripts hätte die richtungsgetrennte Knotenbindung der Fassung 4 — den
eigentlichen Fortschritt dieser Fassung — aus der Datenbank gelöscht. Die Fenster werden
jetzt aus `off_a1`/`off_d1`/`off_a2`/`off_d2` neu gebildet.

## Erledigt: drei Tabellen stammten aus Fassung 3

`ist_takt`, `soll_skelett` und `knoten_kapazitaet` waren seit Fassung 3 nicht neu erzeugt
worden und beschrieben einen Fahrplan mit **64** Vollknoten. Von den 20 Knotenzeiten in
`knoten_kapazitaet` stimmten genau zwei mit dem aktuellen Plan überein, und die beiden
zufällig — Berlin als Anker und Würzburg. `ist_takt` bewertete 875 Taktlagen an 63
Bahnhöfen, von denen 43 längst keine Vollknoten mehr sind.

Nach dem Neulauf: 472 Taktlagen an genau den 20 Vollknoten, 188 Zeilen Soll-Skelett, 20
Zeilen Kapazität. Der ausgewiesene Gleisbedarf ändert sich dabei nicht — er wird allein
aus den Halten je Tag abgeleitet und hängt nicht am Knotenplan.

Ebenfalls behoben: Die Taktbewertung stand in `20_kapazitaet.py` und las die Anteile aus
der gerundeten Anzeigespalte `minuten` zurück. Dadurch kamen 75 der 472 Lagen auf Anteile
über 100 %, und sechs wurden falsch eingestuft. Die Bewertung steht jetzt in
`19_ist_takt.py`, wo die Rohwerte vorliegen.
