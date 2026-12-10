# HLE-beobachtete Kamera-Scrollfolgen

**Gemessen in HLE / berechnet als 16.16:** Aus 5.757 DrawOTag-Tabellen wurden 2.949 DrawOTag-Tabellensamples mit bestätigtem Gameplay in 13 getrennte Scrollfolgen exportiert: 921 DrawOTag-Tabellensamples aus normaler New-Game-Eingabe und 2.028 DrawOTag-Tabellensamples aus künstlicher Debug-Auswahl. Beide Klassen sind getrennt und nicht zu einem Spielweg verbunden. 906 Tabellen nicht unterstützter Klassen und 1.902 Tabellen ohne bestätigtes Gameplay bleiben ausgeschlossen.

| Traceklasse | Szenario | Ladegruppe | Samples | ausgewählte Geometrie vorhanden |
|---|---|---|---:|---|
| normal_new_game_input | new_game | AREA00/1 | 921 | ja |
| artificial_debug_select | AREA06/group1 | AREA06/1 | 180 | ja |
| artificial_debug_select | AREA09/group1 | AREA09/1 | 163 | ja |
| artificial_debug_select | AREA03/group5 | AREA03/5 | 164 | ja |
| artificial_debug_select | AREA09/group2 | AREA09/2 | 164 | ja |
| artificial_debug_select | AREA05/group1 | AREA05/1 | 176 | ja |
| artificial_debug_select | AREA05/group3 | AREA05/3 | 176 | ja |
| artificial_debug_select | AREA00/group1 | AREA00/1 | 176 | ja |
| artificial_debug_select | AREA00/group2 | AREA00/2 | 131 | ja |
| artificial_debug_select | AREA00/group3 | AREA00/3 | 163 | ja |
| artificial_debug_select | AREA13/group1 | AREA13/1 | 188 | nein |
| artificial_debug_select | AREA02/group2 | AREA02/2 | 159 | nein |
| artificial_debug_select | AREA04/group15 | AREA04/15 | 188 | nein |

[Lokaler Scrollviewer-Index](/Volumes/Privat/Projects/tombi-phase0b-private/viewer-runtime-v3/index.html). [Maschinenlesbarer Bericht](camera_viewer.json), [Quelleninterpretation und Reproduktion](../../docs/RUNTIME_CAMERA_VIEWER.md). Alle Koordinatenfolgen, HTML-Payloads und Geometrieansichten liegen außerhalb Git. Die Originalkonverterdaten wurden nicht verändert.

**Weltkamera und Sichtzellenzuordnung unbekannt:** CAMERA_SCROLL.pos enthält vorzeichenbehaftete 16.16-Scrollsteuerwerte mit Offsets und möglicherweise vertauschten Achsen. Der Plot trägt sie ausdrücklich nicht auf Weltgeometrie auf. Es gibt kein Clamping, keine nächste-Zelle-Zuweisung und keinen Frustum-Nachweis. `outside_cells_count=null` ist eine nicht durchführbare Koordinatenraumprüfung, kein gezählter Nullfehler. Für AREA13/1, AREA02/2 und AREA04/15 liegt keine ausgewählte statische Viewerdatei vor; ihre beobachteten Scrollfolgen sind trotzdem zugänglich.

6 automatisierte Tests bestanden. Zusätzlich wurde der JavaScript-Zeichencode mit einem begrenzten DOM-/Canvas-Stub an der ersten und letzten Sampleposition einer normalen und einer Debug-Folge ausgeführt; das ist kein realer Browsertest.

Der historische rohe JSON-Schlüssel `frame` zählt laut `Machine.draw_packets` eine Einheit pro `DrawOTag`-Tabellenübergabe. Er misst keine echten Videoframes. Plot und Bericht kennzeichnen ihn daher als Quelltabellenzähler; es wird keine Samplingrate abgeleitet.
