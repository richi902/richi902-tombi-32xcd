# Umsetzungsfahrplan und Entscheidungstore

Stand: 10.12.2026. Phase 0B erweitert die vorhandene Phase-0-Analyse. Es wurde kein Sega-Spielcode und kein Zielrenderer implementiert; Phase 1 wurde nicht begonnen. [PHASE_0B_REPORT](../reports/PHASE_0B_REPORT.md) enthält Ergebnisse und offene Abnahmen.

## Erledigter Untersuchungsumfang

- **Gemessen:** sauberer case-sensitiver Checkout des fixierten PAL-Rev.-0-Standes; eigener Matchingbuild mit getrenntem Originalvergleich für alle 26 Programme einschließlich MAIN und Overlays. Bytegleiches Linken ist von C-/ASM-Anteilen und einem nativen Port zu unterscheiden.
- **Gemessen im HLE-Interpreter:** instrumentierter Original-MIPS-Code, normaler Spielstart mit Eingabesequenz und separat klassifizierte künstliche Debug-Zustände. Das liefert beobachtete Loader-/Draw-/GTE-/Poolaufrufe und Kamerawörter, keine originale CD-, Audio- oder VBlank-Zeitmessung. Genaue Abdeckung und native Buildblocker: [runtime](../reports/runtime/RUNTIME_REPORT.md).
- **Berechnet:** drei tatsächlich serialisierte, bytegenau rückwandelbare Layouts für 227 WMD-Records. Koordinaten, Attribute und Ordnung bleiben erhalten; Kollision und Events werden nicht verändert.
- **Simuliert:** vier Kamera-/Zellhüllen, 134 Ladegruppen, 329 Standardzellen, Neighbor-Prefetch und referenzbasierte Freigabe. Die großen priorisierten Gruppen passen weiterhin nicht in 32–64 KiB. 11 Drahtgitter-Vergleichsansichten liegen außerhalb Git; dynamische Akteure und Sprite-/Hintergrundräume sind damit nicht vollständig visuell geprüft.
- **Berechnet/geschätzt:** physisch getrennte Budgets mit vollständigen Reservationen und separatem Transform-/Sortierworkspace; 320/256-Breite, Hybrid/CD-only sowie Audio-/Disc-Konflikte. Eine konkrete CPU-Zuordnung folgt daraus nicht.

Die ursprünglichen Disc-/Containeranalysen werden wiederverwendet. Details: [Phase 0](../reports/PHASE_0_REPORT.md), [Geometrieformat](GEOMETRY_FORMAT.md), [Streamingmodell](RESOURCE_STREAMING.md), [Speicherbudget](MEMORY_BUDGET.md).

## Vor einer Portierungsfreigabe offen

1. **Vollständige Lebenszeiten:** fixe Objektpools, Ladeslots, Heap-/Stack-Höchststände, permanente Event-/Inventarressourcen und mehrfache Modellinstanzen versionsgebunden erfassen. Zähler von Allokationsaufrufen sind keine Byte-Peaks. HLE-Audiostubs können tatsächliche Audio-Liveness nicht liefern.
2. **Reale Kamera-/Eventhüllen:** aus beobachteten Kamerawörtern zunächst Projektion, Weltkoordinaten, Drehungen und Grenzen validieren. Die synthetische x-Slab-PVS ist kein Nachweis für Cutscenes, Tiefenwechsel und Scriptdeformationen. Offene Türabschnitte mit geerbtem Zustand, AREA13-Ending, AREA15-Events und AREA18/0→AREA01/5 ausdrücklich nachverfolgen.
3. **Zielkonvertierung vervollständigen:** attributgetrennte Farb-/Normalenwörterbücher und kleinere Verarbeitungspakete prüfen. Die derzeit sicheren konservativen Worst-Case-Chunks überschreiten das Budget. Eigene Textur-/Palettenkonvertierung, dynamische SPR/WPP-Frames, Animationen und unabhängig dekodierbare Nichtgeometrie-Chunks benötigen eigene Nachweise.
4. **Referenzplattform ergänzen:** den dokumentierten nativen macOS-ARM64- beziehungsweise isolierten Portbuild vervollständigen. Bytegleiches MIPS-Linken und ausführbare HLE-Referenz helfen der Semantikprüfung, ersetzen aber keinen vollständigen nativen Gameplay-/Audio-/Timingnachweis.
5. **Konkrete Hardware identifizieren:** PAL-Mega-Drive/32X/Mega-CD-Modell, BIOS sowie EverDrive-Modell/Firmware protokollieren. Boot-/Buskompatibilität folgt nicht aus einem PC-Lauf.

## Empfehlung für Phase 1

**Begründete Empfehlung, geschätzt:** ausschließlich einen begrenzten Hardware-Messprototyp vorbereiten. Hybrid aus maximal 4 MiB ROM und echtem Mega-CD bleibt Ausgangskandidat; reine CD ist die verbindliche Gegenprobe. 320×224, 8 Bit, 50-Hz-PAL-Ausgabe bleibt Ausgangsprofil; 256×224 ist die alternative Messkonfiguration. Weder 25 FPS noch die vorläufige Untergrenze 20 FPS sind belegt. Eine vollständige Spielportierung wird angesichts der Geometrie-/Workspaceüberläufe noch nicht freigegeben.

Originale Schrittreihenfolge und VBlank-Semantik erhalten: `gameMainTask` wartet einen Hauptschleifendurchlauf, dessen Ende mindestens einen PAL-VBlank voraussetzt. Nominell sind das 50 Schritte/s, wenn die Arbeit rechtzeitig fertig wird. Eine stets feste 50-Hz-Originalsimulation mit nachholenden Schritten ist nicht nachgewiesen. Beim getrennten 25-FPS-Rendern darf die Spiellogik deshalb nicht versehentlich halbiert werden; die Entkopplung muss gegen die Referenz geprüft werden.

## Konkreter anschließender Hardwareversuch

| Versuch | Eingabe und Varianten | Aufzuzeichnender Nachweis | Entscheidungsschranke |
|---|---|---|---|
| Boot und ROM | H/CD-only, ROM bis 4.194.304 B, dokumentierte BIOS-/Flashmodulversion | Startprotokoll, tatsächliche Linkermaps, ROM-Abbildgröße | reproduzierbarer Start; kein RAM-Pool überschritten |
| Getrennte Speicher | beide SH2/68000 als noch offene Aufteilungskandidaten, kalte/warme Caches | Code, Stacks mit Wächter, Heaps, Mailboxes und alle Buffer gleichzeitig | 256/512/256-KiB-Grenzen plus alle weiteren physischen Pools einzeln einhalten |
| Transfers | 4/8/16/32-KiB-Fragmente; maximal 8-KiB-SDRAM-Teilkopien; 1M/1M und 2M als getrennte Modi | CRC, Ownership-Sequenz, Latenzverteilung, ROM-/VDP-/Audio-Buslast | keine verfrühte Bankfreigabe, keine beschädigten Daten; gemessene Fristen eingehalten |
| Geometrie | AREA06/1, AREA09/1, AREA03/5, AREA00/1–3; klein AREA04/6, mittel AREA14/8 | aktive/prefetched Bytes, Transform-/Sortierarrays, Referenzbildfehler, PVS-Fehler | sämtliche gleichzeitigen Daten passen; keine fehlenden relevanten Polygone |
| Bild-/Spritepfad | zusätzlich AREA09/2, AREA05/1 und /3 | konvertierte Textur-/Paletten-Liveness, Sprite-/Animationsbedarf | eigene Texturbudgets und vollständige Szene einschließlich Hintergründen nachgewiesen |
| Auflösung/Rendern | identische Daten und Kamera, 320/256×224×8 Bit | Framezeiten über mindestens 10.000 Renderframes je ausgewähltem Zustand, Median/p95/p99/Max, VBlank-Spacings | Ziel 40 ms/25 FPS; vorläufig maximal 50 ms/20 FPS, Ausreißer gesondert bewerten |
| Audio/Disc | laufender PCM-Strom plus Daten, CDDA-Unterbrechung/Wiederaufnahme, Gebietswechsel mit Ladepause | Unterläufe, Transferlatenz, Seek-/Resumezeiten und Pufferhöchststände | keine unangekündigte Audio-Unterversorgung, Ladepause explizit und messbar |
| Logiktempo | identische Eingaben und zustandsgebundene Referenzschritte | Spieler-/Event-/Animationszustand je Simulationsschritt | keine Änderung von Schrittfolge oder Spieltempo |

Die Framezeitgrenzen sind **berechnete Ziele**, keine Ergebnisse. 25 FPS entspricht nominal zwei 50-Hz-VBlanks. 20 FPS benötigt ein 2/3-VBlank-Muster; Mittelwert und Darstellungspacing sind getrennt zu prüfen. Aus einem einfacheren 256-Pixel-Bild oder einem Drahtgitterbild folgt keine vollständige Rendererleistung.

**Änderungskriterien:** Überschreitung eines einzigen Pools, fehlende Geometrie, falsche Event-/Animationsbindungen, verändertes Logiktempo, wiederkehrende Audio-Unterläufe, unklare Bankownership oder Zielzeiten über der vereinbarten Grenze. Dann Datenlayout, Streaminghülle oder Aufteilung gezielt ändern und die betroffenen Nachweise wiederholen. Keine endgültige CPU-Zuordnung vor vergleichenden Linker-/Bus-/Zeitmessungen.

## Spätere Phasen

Erst nach positiver Auswertung: versionsgebundener Logikkern und Zielconsumer des Konverters; anschließend alle Gebiete, Events und Sprachen, schließlich Audio-/Save-/Langzeittests und Hardwarematrix. Jede Erweiterung wird gegen den unveränderten PAL-Referenzstand geprüft. Kein geplanter Schritt ist hier als abgeschlossen markiert.
