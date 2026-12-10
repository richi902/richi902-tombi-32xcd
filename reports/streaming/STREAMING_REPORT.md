# Phase 0B – Streaming-Simulation

**Art:** berechnet/simuliert aus gemessenen statischen Metadaten; I/O-, Workspace- und Codeannahmen geschätzt. Keine Gameplay-Traces, keine Bildratenmessung.

134 Abschnittsgruppen (Sprache 0), 329 synthetische Kamerazellen. `group` ist die Ladegruppennummer, `runtime_section = group - 1`. AREA15 hat keinen eigenständigen Loader.

## Geometrie und Workspace

Aktive/prefetched serialisierte Chunks, gespeicherte dynamische Banken, PVS/Header und zusätzlich 64 + 16 × Zellzahl Byte Cache-Verzeichnis zählen gleichzeitig. Konverterdaten enthalten die dynamischen Banken bereits; sie werden nicht nochmals pauschal addiert. Mehrfachinstanzen bleiben unbekannt.

| Geometrieslot | Gruppen mit Zellen | alle Zellen im Slot | zusätzlich Workspace passend | größter kompletter Bedarf |
|---:|---:|---:|---:|---:|
| 32768 B | 134 | 87 | 84 | 342446 B |
| 40960 B | 134 | 90 | 84 | 342446 B |
| 49152 B | 134 | 90 | 84 | 342446 B |
| 65536 B | 134 | 96 | 84 | 342446 B |

Workspace ist ein geschätztes Arraylayout: 12 B pro transformiertem Kandidatenvertex + 8 B pro Polygon-Sortierrecord, verglichen mit 16 KiB. Das ist eine explizite Speicherschranke, kein Zielrenderer. Ein anderer mehrstufiger Renderer könnte diese Arrays begrenzen, müsste dann aber erneut vermessen werden.

Ein Slot-Fit allein bestätigt weder Textur-/Animationsbelegung noch Ereigniszustände, Kollisionsverarbeitung oder echte Framezeit. Die hier gespeicherten dynamischen Banken sind keine nachgewiesene Obergrenze mehrfach instanzierter Modelle.

## Priorisierte Abschnitte bei 40 KiB

| Ladegruppe | max. Geometrie inkl. Verwaltung | max. Workspace | Zellen passend |
|---|---:|---:|---:|
| AREA00/1 | 239629 B | 111244 B | 0/7 |
| AREA00/2 | 239629 B | 111244 B | 0/7 |
| AREA00/3 | 239629 B | 111244 B | 0/7 |
| AREA03/5 | 203701 B | 93192 B | 0/9 |
| AREA05/1 | 616 B | 144 B | 1/1 |
| AREA05/3 | 616 B | 144 B | 1/1 |
| AREA06/1 | 342446 B | 115428 B | 0/10 |
| AREA09/1 | 256470 B | 117968 B | 0/8 |
| AREA09/2 | 4085 B | 2136 B | 1/1 |

## Physisch getrennte Pools

Jede Poolreservierung zählt einschließlich Reserve, Transfer, Dekompression, Stacks und Metadaten. Keine Framebuffer- oder CD-RAM-Reserve wird in SDRAM umgerechnet. Ausgangspunkt sind die Phase-0-Stressallokationen; der Geometrieslot wird variiert. Im Program RAM werden die bestehenden 96 KiB kalten Daten in 64 KiB Geometrie-Fenster und 32 KiB sonstige kalte Daten unterteilt.

| Architektur | Slot | SDRAM-Überlauf | Program-RAM-Überlauf |
|---|---:|---:|---:|
| hybrid | 32768 B | 0 B | 0 B |
| hybrid | 40960 B | 0 B | 0 B |
| hybrid | 49152 B | 8192 B | 0 B |
| hybrid | 65536 B | 24576 B | 0 B |
| cd_only | 32768 B | 16384 B | 49152 B |
| cd_only | 40960 B | 24576 B | 49152 B |
| cd_only | 49152 B | 32768 B | 49152 B |
| cd_only | 65536 B | 49152 B | 49152 B |

320 × 224 × 8 Bit braucht 72.192 B je Framebufferbank einschließlich 512 B Zeilentabelle. 256 × 224 braucht 57.856 B. Die Einsparung von 14.336 B je Bank und 20 % Pixelarbeit erzeugt keine SDRAM-Erweiterung; eine Bildratensteigerung wurde nicht gemessen.

## VRAM-Schreibbelegung

Die exakte Rechteckunion dedupliziert überschreibende GRPX-Writes von Basis + Abschnitt. Sie beschreibt berührte PS1-VRAM-Wörter; SYSTEM- und dynamische WPP/Sprite-Uploads, tatsächlich abgetastete Texel, endgültige Zielpaletten und zeitliche Liveness sind damit nicht erfasst.

| Ladegruppe | Uploadsumme | Rechteckunion | Wiederholte Writes |
|---|---:|---:|---:|
| AREA00/1 | 655360 B | 647168 B | 8192 B |
| AREA00/2 | 655360 B | 647168 B | 8192 B |
| AREA00/3 | 655360 B | 647168 B | 8192 B |
| AREA03/5 | 589824 B | 581632 B | 8192 B |
| AREA05/1 | 524288 B | 520192 B | 4096 B |
| AREA05/3 | 524288 B | 520192 B | 4096 B |
| AREA06/1 | 360448 B | 352256 B | 8192 B |
| AREA09/1 | 655360 B | 647168 B | 8192 B |
| AREA09/2 | 688128 B | 647168 B | 40960 B |

Die obersten 32 VRAM-Zeilen werden separat ausgegeben; die Lage allein klassifiziert sie nicht vollständig als tatsächlich verwendete Paletten.

## Freigabe und I/O

Der synthetische Zellenlauf verarbeitet 329 Snapshots mit echten Chunk-IDs. Nicht mehr referenzierte Chunks werden vor neuen Allokationen freigegeben; benötigte prefetched Chunks bleiben erhalten. Am Gruppenwechsel bleiben keine Daten der alten Gruppe liegen, nach Abschluss bleiben 0 B. Permanente ROM-Kategorien sind im eigenen ROM-Pool reserviert; dynamische Referenzbindungen des Originals sind noch ungemessen.

Die Transportsimulation fragmentiert Transfers rechnerisch in höchstens 32 KiB auf der Program-/Word-RAM-Seite und kopiert sie in höchstens 8-KiB-Teilfragmenten durch die separat reservierten 12 KiB SDRAM-Transferpuffer. Alle Dekodierpuffer und beide getrennten 128-KiB-Word-RAM-Banken bleiben zusätzlich reserviert. Es wird keine direkte SH2-Adressierbarkeit des Program RAM angenommen. Kein Hardware-Transfer wurde ausgeführt.

Geschätzte Szenarien: 100 KiB/s effektive oder idealisierte 150 KiB/s 1x-Mode-1-Datenrate (75 Sektoren/s × 2048 B), 24 KiB/s PCM-Stromkonkurrenz, 500 oder 150 ms Seek; CDDA wird für Datenzugriffe unterbrochen und erhält zusätzlich 500 ms Wiederanlauf. 150 KiB/s ist eine theoretische sequenzielle Obergrenze, kein gemessener nachhaltiger Durchsatz. Gleichzeitige ununterbrochene CDDA-Wiedergabe und zufällige Datenzugriffe werden nicht vorausgesetzt. `io_scenarios.csv` trennt Originaldatei-Ladehüllen von konvertierter Geometrie allein; sie sind keine komplette Zielformat-Disc.

`cell_io.csv` nennt nötige Transferzeit pro synthetischem Zellwechsel, aber keine eingehaltenen Fristen: reale Kamerageschwindigkeit/Verweildauer fehlen. Gebietswechsel dürfen Ladepausen verwenden. Monolithisch expandierende Originalcontainer oberhalb 64 KiB passen nicht in das reservierte Dekompressionsfenster und müssen vorab unabhängig neu gepackt werden.

## Offene Semantik und nächste Messung

`open_issues.json` bindet AREA13/1, AREA15, AREA18/0 → AREA01/5 sowie dynamische Bindungen an den untersuchten statischen Stand. Die letzte Route bleibt unerwiesen. Endszene und Eventressourcen werden nicht als normale Kamera-/Exit-Tabelle interpretiert.

Vor Phase-1-Freigabe: (1) echte PAL-Rev0-Laufzeitpfade samt dynamischen Instanzen tracen; (2) Kamera-PVS mit realen Winkel-/Eventhüllen nachweisen; (3) Word-RAM-Ownership und 4/8/16/32-KiB-Transfers inklusive gleichzeitiger Audioarbeit messen; (4) Linkermaps/Stacks prüfen; (5) 320/256-Breite bei gleicher Szene auf Hardware testen. 25 FPS entsprechen berechnet 40 ms, 20 FPS 50 ms pro Renderbild. Eine CPU-Aufteilung ist damit noch nicht entschieden.

## Reproduktion

```sh
python3 tools/phase0b_streaming.py
python3 -m unittest discover -s tests -p 'test_streaming_phase0b.py' -v
```

Eingangshashes: `summary.json`. Vollständige Allokationen: `pool_scenarios.json`. Zellen/Gruppen: `cells.csv`, `groups.csv`. Ownership und I/O: `lifecycle.csv`, `cell_io.csv`, `io_scenarios.csv`.
