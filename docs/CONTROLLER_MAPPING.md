# Controllerbelegung

Verbindliche Standardbelegung für spätere Spiellogik, Mega-Drive-6-Tasten-Pad:

| Mega Drive | PS1 | Funktion |
|---|---|---|
| Steuerkreuz | Steuerkreuz | Bewegung |
| A | Quadrat | Interaktion / Rennen |
| B | Kreuz | Springen |
| C | Kreis | Waffe |
| X | L1 | Kamera |
| Y | Dreieck | Inventar |
| Z | R1 | Kamera |
| Start | Start | Pause |
| Mode | Select | Spielmenü |

Originalkombinationen und Sonderaktionen bleiben verbindlich. Phase 1A implementiert keine Spiellogik und ändert diese Zuordnung nicht. `PAD_*` in `src/native/platform.h` und die 68000-Abfrage in `src/boot/md_start.s` liefern die dafür erforderlichen Bits. TH-Handshakes erkennen drei beziehungsweise sechs Tasten; sechs Tasten sind Voraussetzung für den vollständigen Diagnoseumfang. Echte Pad-Timingqualifikation steht aus.

## Separates Diagnosemenü

| Eingabe | Diagnosefunktion |
|---|---|
| Mode | Menü öffnen / schließen |
| Hoch / Runter im Menü | Einstellung 0–7 auswählen |
| A, C, Links oder Rechts im Menü | Wert vorwärts durchschalten |
| Steuerkreuz außerhalb des Menüs | Kamera x/z verschieben |
| X / Z außerhalb des Menüs | Kamera schwenken |
| Y | Vorschau pausieren / fortsetzen |
| B | Kompaktes HUD / vollständige Messanzeige |
| Start | Automatische Benchmarkmatrix für die gewählte Szene starten |
| Links / Rechts nach Abschluss | Ergebnisfall 0–1439 wechseln |
| Start nach Abschluss | Ergebnisansicht verlassen |

Einstellungen: **0** Profil, **1** Szene, **2** Polygonlast, **3** Arbeitslast, **4** SH2-Aufteilung, **5** ROM/SDRAM, **6** konzentrierter Overdraw, **7** Kamera zurücksetzen. Beide Richtungstasten zum Ändern schalten vorwärts; Rückwärtswahl ist derzeit nicht implementiert.

Arbeitslasten: Flat, eine Textur, mehrere Texturen, nur Sprites, texturierte Polygone plus Sprites, flache Polygone plus Sprites. Damit lassen sich Texturierung und Sprites durch Wahl der entsprechenden Arbeitslast ein- und ausschalten. Der letzte Zustand ist eine zusätzliche manuelle Gegenprobe; die Automatik enthält die ersten fünf.

`CONTROLLER RAW BITS` zeigt den letzten gelesenen Zustand dezimal: Up=1, Down=2, Left=4, Right=8, B=16, C=32, A=64, Start=128, Z=256, Y=512, X=1024, Mode=2048; Typbit 4096 wird separat vom Treiber geliefert. Tastenänderungen müssen mindestens eine Diagnoseschleife lang gehalten werden. Bei langsamen Fällen entsprechend länger drücken. Während der automatischen Messung keine Kameraeingaben; Start startet die Folge erneut.
