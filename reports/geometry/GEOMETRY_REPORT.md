# Phase 0B – Geometriekonvertierung und Sichtzellen

**Art:** berechnet aus gemessenen Originalbytes; Kamerazellen und Prefetch simuliert. Keine Gameplay-Sichtbarkeit oder Zielhardwareleistung.

227 WMD-Laderecords, 109 byteverschiedene Quellmodelle, 134 Abschnittsgruppen (Sprache 0). Alle drei Layouts byteidentisch ins ursprüngliche WMD zurückgewandelt. Auch leere Ladegruppen sind in der Population enthalten.

| Layout | Bytes über alle Laderecords | Anteil der Originalbytes |
|---|---:|---:|
| Original WMD | 8424760 | 100 % |
| corner_indexed | 7742248 | 91.90 % |
| indexed | 6539896 | 77.63 % |
| packed | 6173439 | 73.28 % |

Summen enthalten mehrfach geladene Modelle und sind keine gleichzeitigen Arbeitssets. Originalkoordinaten, Attribute, Reihenfolge, Normalen und unbekannte Padding-/Schlussbytes bleiben erhalten. Kollision, Events, Animation, Morphs, Audio und Texturen werden nicht verändert.

## Priorisierte und repräsentative Gruppen

| Ladegruppe | WMD-Quelle der Abschnittsgruppe | packed derselben Gruppe | statische Raumkandidaten (Polygone) | max. Geometrie inkl. Prefetch/dynamischer Basisbanken/Zellmetadaten |
|---|---:|---:|---:|---:|
| AREA00/1 | 260768 B | 216699 B | 3721 | 239453 B |
| AREA00/2 | 260768 B | 216699 B | 3721 | 239453 B |
| AREA00/3 | 260768 B | 216699 B | 3721 | 239453 B |
| AREA03/5 | 254264 B | 181465 B | 5062 | 203493 B |
| AREA04/6 | 7152 B | 5542 B | 171 | 9653 B |
| AREA05/1 | 0 B | 0 B | 0 | 536 B |
| AREA05/3 | 0 B | 0 B | 0 | 536 B |
| AREA06/1 | 327132 B | 285194 B | 6910 | 342222 B |
| AREA09/1 | 297972 B | 239418 B | 4124 | 256278 B |
| AREA09/2 | 660 B | 610 B | 0 | 4005 B |
| AREA14/8 | 64044 B | 51742 B | 980 | 59947 B |

`group` ist die Loadergruppe; Debug-/Laufzeitsection ist `group - 1`. Quell-/Layoutspalten betreffen nur die Abschnittsgruppe, das Arbeitsset enthält zusätzlich Basisbanken. Statische Polygone sind kind 0x50; andere gespeicherte Banken werden ungeachtet ihrer lokalen Koordinaten vollständig gehalten. Mehrfachinstanzen bleiben unbekannt. Leere statische Gruppen AREA05/1, /3 und AREA09/2 sind keine bestandene vollständige Grafikprüfung.

## Vergleich der synthetischen Kamerahüllen

| Ladegruppe | Schritt / Fenster in Quellkoordinateneinheiten | Zellen | max. Geometrie inklusive Prefetch | fehlende Kandidaten in beschriebener Hülle |
|---|---:|---:|---:|---:|
| AREA00/1 | 256 / 512 | 14 | 182678 B | 0 |
| AREA00/1 | 512 / 1024 | 7 | 239453 B | 0 |
| AREA00/1 | 1024 / 2048 | 4 | 238771 B | 0 |
| AREA00/1 | 2048 / 4096 | 2 | 237532 B | 0 |
| AREA03/5 | 256 / 512 | 17 | 135822 B | 0 |
| AREA03/5 | 512 / 1024 | 9 | 203493 B | 0 |
| AREA03/5 | 1024 / 2048 | 5 | 209805 B | 0 |
| AREA03/5 | 2048 / 4096 | 3 | 207608 B | 0 |
| AREA06/1 | 256 / 512 | 19 | 220501 B | 0 |
| AREA06/1 | 512 / 1024 | 10 | 342222 B | 0 |
| AREA06/1 | 1024 / 2048 | 5 | 369020 B | 0 |
| AREA06/1 | 2048 / 4096 | 3 | 369093 B | 0 |
| AREA09/1 | 256 / 512 | 16 | 197552 B | 0 |
| AREA09/1 | 512 / 1024 | 8 | 256278 B | 0 |
| AREA09/1 | 1024 / 2048 | 4 | 263219 B | 0 |
| AREA09/1 | 2048 / 4096 | 2 | 261425 B | 0 |

Alle Tiefen bleiben erhalten; keine Verdeckungs- oder Rückseitenannahme. Die Garantie gilt ausschließlich für die jeweils beschriebene orthographische x-Slab-Hülle. Originalfrusta, Drehungen und Eventdeformationen sind nicht abgedeckt. Das 512/1024-Standardmodell enthält 329 Zellen. Konvertergrößen enthalten serialisierte Chunks, Source-Ordinalmaps, PVS, Zellheader, Chunkdirectory und vollständige gespeicherte dynamische Banken. Der Streamingbericht ergänzt Cacheverwaltung und separate Transform-/Sortierarrays, Transfer, Decode sowie alle anderen Pools.

Keines der vier Experimente bringt AREA06/1, AREA09/1 oder AREA03/5 in einen 32–64-KiB-Slot. Das Ergebnis ist ein überprüfbarer negativer Befund dieses sicheren Layout-/Zellmodells und kein Unmöglichkeitsbeweis für camera-kalibrierte PVS oder andere Datenlayouts.

## Artefakte und Prüfungen

Berichte: `blocks.json` (Hashes/Größen je Slice), `summary.json` (alle Gruppen), `cells.csv` (gleichzeitige Standardarbeitssets), `cell_experiments.json` (vier Hüllen mit Minimum/Median/Maximum/p90/p95/p99). Perzentile beziehen sich auf gleich gewichtete synthetische Zellen, nicht auf Gameplayzeit.

[Format und Reproduktion](../../docs/GEOMETRY_FORMAT.md) · [Viewer und Vergleichsbilder](VIEWER_REPORT.md) · [Streamingprüfung](../streaming/STREAMING_REPORT.md). Alle konvertierten Ressourcen und Bilder liegen außerhalb Git. Acht synthetische Format-/PVS-Tests prüfen Rundlauf, UV-Nähte, Normalen/Kommandos, Signed-Grenzen, Chunkgrenzen, ungültige Referenzen und beschädigte Eingaben.
