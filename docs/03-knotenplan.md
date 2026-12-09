# Der Knotenplan

## Die zwanzig Vollknoten

Vollknoten sind die Bahnhöfe, an denen alle Züge in ein gemeinsames Zeitfenster gezwungen
werden, damit jeder Anschluss in jede Richtung besteht. Alle übrigen 246 Fernverkehrs-
bahnhöfe sind **Durchgangshalte**: Der Zug hält dort, wann immer es sein Laufweg ergibt,
ohne Bindung an eine Knotenminute.

Anker ist Berlin Hbf auf :00. Ri1 und Ri2 sind die beiden Fahrtrichtungen; ihre Fenster
dürfen sich um wenige Minuten unterscheiden — das ist der Freiheitsgrad, der die
beidseitige Knotenbindung überhaupt erst möglich macht (siehe [Methodik](02-methodik.md)).

| Vollknoten | Knotenzeit | Ankunft | Abfahrt | Kanten |
|---|---|---|---|---|
| Berlin Hbf | :00 / :30 | Ri1 :58 · Ri2 :55 | Ri1 :05 · Ri2 :02 | 8 |
| Dortmund Hbf | :00 / :30 | Ri1 :58 · Ri2 :56 | Ri1 :03 · Ri2 :02 | 7 |
| Dresden Hbf | :00 / :30 | Ri1 :58 · Ri2 :55 | Ri1 :05 · Ri2 :02 | 2 |
| Hannover Hbf | :00 / :30 | Ri1 :56 · Ri2 :58 | Ri1 :02 · Ri2 :03 | 11 |
| Kassel-Wilhelmshöhe | :00 / :30 | Ri1 :55 · Ri2 :58 | Ri1 :05 · Ri2 :05 | 8 |
| München Hbf | :00 / :30 | Ri1 :55 · Ri2 :55 | Ri1 :05 · Ri2 :02 | 6 |
| Stuttgart Hbf | :00 / :30 | Ri1 :58 · Ri2 :58 | Ri1 :02 · Ri2 :02 | 6 |
| Leipzig Hbf | :01 / :31 | Ri1 :56 · Ri2 :56 | Ri1 :06 · Ri2 :06 | 5 |
| Duisburg Hbf | :10 / :40 | Ri1 :08 · Ri2 :08 | Ri1 :12 · Ri2 :15 | 7 |
| Frankfurt(Main)Hbf | :14 / :44 | Ri1 :09 · Ri2 :12 | Ri1 :16 · Ri2 :17 | 13 |
| Fulda | :14 / :44 | Ri1 :12 · Ri2 :09 | Ri1 :19 · Ri2 :16 | 8 |
| Bremen Hbf | :15 / :45 | Ri1 :13 · Ri2 :13 | Ri1 :17 · Ri2 :17 | 3 |
| Hamburg Hbf | :15 / :45 | Ri1 :13 · Ri2 :12 | Ri1 :17 · Ri2 :17 | 4 |
| Mannheim Hbf | :18 / :48 | Ri1 :14 · Ri2 :13 | Ri1 :20 · Ri2 :23 | 10 |
| Karlsruhe Hbf | :19 / :49 | Ri1 :14 · Ri2 :17 | Ri1 :21 · Ri2 :24 | 5 |
| Münster(Westf)Hbf | :21 / :51 | Ri1 :16 · Ri2 :19 | Ri1 :23 · Ri2 :25 | 5 |
| Erfurt Hbf | :28 / :58 | Ri1 :23 · Ri2 :23 | Ri1 :33 · Ri2 :33 | 7 |
| Köln Hbf | :29 / :59 | Ri1 :24 · Ri2 :25 | Ri1 :34 · Ri2 :31 | 7 |
| Nürnberg Hbf | :29 / :59 | Ri1 :24 · Ri2 :24 | Ri1 :34 · Ri2 :34 | 6 |
| Würzburg Hbf | :29 / :59 | Ri1 :27 · Ri2 :27 | Ri1 :31 · Ri2 :31 | 8 |

Es bilden sich zwei Taktfamilien. Zwölf Knoten liegen an der vollen und halben Stunde,
zwischen :28 und :01 (Berlin, Dortmund, Dresden, Hannover, Kassel-Wilhelmshöhe, München,
Stuttgart, Leipzig, Erfurt, Köln, Nürnberg, Würzburg); acht liegen dazwischen auf :10 bis :21
(Duisburg, Frankfurt, Fulda, Bremen, Hamburg, Mannheim, Karlsruhe, Münster).
Diese Gruppierung ist nicht gesetzt, sondern Ergebnis der Optimierung — sie spiegelt die
Fahrzeiten zwischen den Knoten.

## Wie viele Vollknoten verträgt das Netz?

Jeder Vollknoten kauft Anschlüsse mit Fahrzeit. Gerechnet wurden Knotenmengen von 16 bis 64,
jeweils exakt gelöst, und für jede die mittlere Verlängerung der Reisezeit gegenüber dem
heutigen Fahrplan bestimmt — gewichtet nach Bedienhäufigkeit der Linien.

| Variante | Vollknoten | Netzkanten | Ø Reserve | Sollband | Reisezeit gegenüber heute |
|---|---|---|---|---|---|
| Top 16 nach Verkehr | 16 | 56 | 5.06 % | 69.7 % | +17.7 min |
| K16 kuratiert | 16 | 53 | 5.08 % | 61.0 % | +15.3 min |
| Top 20 nach Verkehr | 20 | 69 | 5.24 % | 67.0 % | +19.7 min |
| K20 kuratiert | 20 | 68 | 6.7 % | 59.0 % | +18.8 min |
| Top 24 nach Verkehr | 24 | 81 | 6.86 % | 60.9 % | +24.1 min |
| K24 kuratiert | 24 | 80 | 5.7 % | 63.6 % | +22.6 min |
| Top 30 nach Verkehr | 30 | 99 | 6.74 % | 53.1 % | +28.6 min |
| Top 40 nach Verkehr | 40 | 125 | 8.42 % | 53.2 % | +33.5 min |
| Top 64 nach Verkehr | 64 | 173 | 7.65 % | 61.8 % | +38.5 min |

**Jeder zusätzliche Vollknoten kostet rund eine halbe Minute mittlere Reisezeit.** Die
Fahrzeitreserve je Kante bleibt dabei nahezu unverändert — sie verteilt sich nur auf mehr
Knoten, und jede Fahrt sammelt mehr davon ein.

Gewählt wurde **K20 kuratiert**: zwanzig Vollknoten, geografisch ausgewogen und zugleich
die Bahnhöfe mit den meisten Umsteigebeziehungen. Die Werte in der Tabelle stammen aus dem
einseitigen Vergleichsmodell; der finale Plan mit beidseitiger Knotenbindung erreicht
8,1 % mittlere Reserve (Sollband 52,6 %) und +20,8 Minuten mittlere Reisezeit. Er ist bis auf
die eingestellte Optimalitätslücke von 0,4 % bewiesen optimal.

## Kantenplan

Die 68 Netzkanten mit Systemfahrzeit, Soll-Fahrzeit je Richtung und resultierender Reserve
stehen in der Datenbanktabelle `itf_ergebnis` und im Excel-Blatt „ITF Kanten Soll".

Die Soll-Zeiten unterscheiden sich je Richtung, weil die Knotenfenster je Richtung anders
liegen dürfen. Keine einzige Kante wird in irgendeiner Richtung schneller befahren als
heute.

## Der Sonderfall Sprinter

Ein Sprinter ist nur an seinen beiden Metropolknoten taktgebunden, nicht an den Knoten
dazwischen. Bindet man ihn auch dort, verliert er seinen Vorsprung. Das ist die Regel, die die Prioritätenordnung
auf der Fahrplanebene wirksam macht.
