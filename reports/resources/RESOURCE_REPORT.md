# Ressourcen aller Gebiete

2287 Dateien; 816 GAM-Container vollständig dekodiert; 17199 Laderecords in 2232 Gruppen über alle neun Varianten; 0 Decoderfehler. Für Sprachindex 0: 227 WMD-Blöcke exakt validiert.

Gemessen: Dateigrößen, GAM-Dekodierung und streng validierte Ressourcensätze. Berechnet: Summen. Unbekannt: tatsächliche Laufzeitbelegung, aktive Polygone pro Bild, Nachbarübergänge. Alle-Ladelisten-Summen können Ressourcen mehrfach zählen.

| Gebiet | Dateien | gespeichert | GAM-expandierte Container | Gruppen (Sprache 0) | größter validierter Gruppen-Polygonbestand | WMD validiert/gesamt |
|---|---:|---:|---:|---:|---:|---:|
| AREA00 | 74 | 5888059 | 7158670 | 7 | 4947 | 13/13 |
| AREA01 | 72 | 5688404 | 6908634 | 6 | 3833 | 14/14 |
| AREA02 | 104 | 6627747 | 7599182 | 7 | 2728 | 9/9 |
| AREA03 | 82 | 5957668 | 7803940 | 7 | 5329 | 16/16 |
| AREA04 | 105 | 6222472 | 8414352 | 21 | 4394 | 38/38 |
| AREA05 | 78 | 6262769 | 7048416 | 5 | 101 | 3/3 |
| AREA06 | 60 | 4569554 | 4975174 | 4 | 6910 | 5/5 |
| AREA07 | 72 | 5689486 | 6926370 | 6 | 3879 | 14/14 |
| AREA08 | 70 | 4872641 | 5409442 | 5 | 101 | 3/3 |
| AREA09 | 76 | 5005191 | 6185424 | 8 | 5521 | 8/8 |
| AREA10 | 95 | 6159617 | 8401754 | 10 | 4515 | 22/22 |
| AREA11 | 63 | 4472974 | 4828250 | 6 | 1519 | 5/5 |
| AREA12 | 104 | 5754743 | 7467956 | 21 | 4347 | 38/38 |
| AREA13 | 60 | 3071715 | 3300094 | 3 | 370 | 3/3 |
| AREA14 | 79 | 4377027 | 5834636 | 9 | 1499 | 15/15 |
| AREA15 | 18 | 56353 | 202360 | 0 | unbekannt | 0/0 |
| AREA16 | 77 | 5452184 | 5759136 | 8 | 149 | 6/6 |
| AREA17 | 84 | 5480452 | 6074226 | 12 | 101 | 6/6 |
| AREA18 | 60 | 4344559 | 4680508 | 4 | 402 | 5/5 |
| AREA19 | 99 | 8895405 | 9253074 | 4 | 101 | 2/2 |

Die Polygonzahlen betreffen gespeicherte Modelle einer Ladegruppe, nicht Sichtbarkeit oder Renderlast. Gruppen mit nicht validierten WMD-Blöcken werden nicht als vollständiger Gruppenbestand ausgewiesen. `errors.csv` dokumentiert jede Decoderlücke aller Varianten. `load_groups.csv` enthält alle neun Sprach-Indizes und die Ressourcenabhängigkeiten. `resource_blocks.csv` enthält Geometrie, Uploadrechtecke, SPR/WPP/WHM-Zählungen und Decoderstatus.

Größter gespeicherter Gebiets-Dateibestand: AREA19 mit 8895405 Bytes. Größter validierter Polygonbestand einer einzelnen Ladegruppe: AREA06 Gruppe 1 mit 6910 Polygonen, 25046 Vertexecken und 5819 über WMD-Blöcke summierten eindeutigen xyz-Koordinaten. Dies ist kein pro Frame sichtbarer Polygonbestand.

Größte vollständig expandierte Quelldateisumme einer Gruppe: AREA05 Gruppe 1 mit 1218500 Bytes. Größte nicht-GRPX-Ressourcenschnittsumme Basis plus Abschnitt: AREA00 Gruppe 3 mit 1065088 Bytes. Beide Werte sind Ressourcenbestände und keine gemessenen Laufzeitpeaks.
