# Phase 1A – konkreter Hardwaretest

**Status: nicht durchgeführt.** Boot, Bildausgabe, Timing und Controller sind für diese ROM noch nicht auf echter Hardware qualifiziert. Ziel: europäisches Mega Drive + 32X + Mega-CD, PAL 50 Hz, Mega EverDrive **V1, Firmware 7, OS 9**, ohne Erweiterungs-RAM. Firmware, FPGA-Konfiguration und OS unverändert lassen. Die ROM enthält keine EverDrive-Mapper-/RAM-Schreibzugriffe und keinen CD-/Backup-RAM-Treiber.

## Vorbereitung und Boot

1. Nach [Buildanleitung](BUILD_PHASE_1A.md) zuerst die synthetische ROM erzeugen. `SHA256SUMS` prüfen. ROM-Dateigröße muss ≤4.194.304 Byte sein. ROM-Hash, Git-Stand und `build.json` in das Testprotokoll übernehmen.
2. Konsolen-/32X-Revision, PAL-BIOS, Mega-CD-Modell/BIOS, EverDrive V1 FW7/OS9, Controller und Videoverkabelung notieren. Keine RAM-Karte anschließen. Mega-CD kann angeschlossen bleiben; es wird nicht angesprochen.
3. Nur `build/phase1a/synthetic/tombi-phase1a.32x` normal auf die SD-Karte kopieren und über das unveränderte EverDrive-Menü starten. Keine Firmware-/OS-Dateien ersetzen. Keinen abweichenden Mapper-Modus erzwingen.
4. Kaltstart mindestens zehnmal prüfen; anschließend zehn Warm-/Reset-Starts. Startbild, lesbares VDP-HUD, synthetische Flächen und stabilen Bildwechsel fotografieren. Die Bootschleife führt 200 Szenen-/Cache-Reloads aus; der Slavestatus muss vor der Vorschau bereit sein. Eine Verzögerung beim ersten Bild ist zulässig.
5. Bei schwarzem Bild oder Hänger: Test als **FAIL / unqualifiziert** protokollieren, keine Benchmarkwerte eintragen. MD-VDP-Ausgabe, Boot-Handshake und SH2-Entry/Stack getrennt untersuchen. Ohne native Bootqualifikation keine Aussage über EverDrive-Kompatibilität machen.

## Funktion und Stabilität

6. [Controllerbelegung](CONTROLLER_MAPPING.md) prüfen. Mit B die vollständige Anzeige öffnen und `CONTROLLER RAW BITS` beim Halten jeder Taste fotografieren. Mode, X/Y/Z und Kombinationen prüfen; bei langsamen Fällen Tasten länger als einen Renderdurchlauf halten.
7. Mit Mode das Menü öffnen. Einstellungen 0–7 durchgehen. HIGH/MEDIUM/LOW/MINIMUM müssen eine zentrierte, jeweils unterschiedlich große Renderfläche zeigen. Im kompakten HUD (B) bleibt die Szene besser sichtbar. Keine verlorenen Zeilen oder falschen Farbpaletten nach Wechseln.
8. Alle Laststufen 100/250/400/500/750/1.000, alle sechs manuellen Arbeitslasten, beide Quellen und drei CPU-Modi prüfen. Sprite-Loch/Transparenz sowie 4-/8-bpp-Muster vergleichen. Zeilenmodus darf keine Naht in der Mitte erzeugen; Transformmodus darf die Überdeckungsreihenfolge nicht verändern.
9. Kamera vor/zurück und seitlich bewegen, X/Z schwenken. Near-/Rand-Clipping auf Löcher, gespiegelte Texturen, abstürzende Polygone und Überläufe prüfen. Kamera außerhalb der darstellbaren Grenze kann kontrolliert abbrechen. Kamera über Menüpunkt 7 zurücksetzen.
10. Mindestens 100 manuelle Szenen-/Quellenwechsel, darunter zurück auf SYNTHETIC, anschließend 30 Minuten Laufzeit. Erwartung: konstante Cachehöchststände je Ressourcenbestand, keine Wächterfehler, kein Hänger. Guards und begrenzte Arrays sind kein Ersatz für diesen Hardwarelauf.
11. Erst danach die private Original-ROM lokal starten. Szenen AREA00 G1, AREA06 G1, AREA09 G1, AREA03 G5, AREA09 G2 auswählen; für den vollständigen Ausschnitt Last 500 oder 1.000 wählen. Teilgeometrie und synthetischer Marker sind beabsichtigt. AREA09 G2 ist ein **unplatziertes Modellbank-Beispiel**, kein vollständiges Gebiet.

## Timer zuerst qualifizieren

FRT läuft pro SH2 mit CPU/128. Zwei Bytezugriffe, High zuerst, lesen den gelatchten Zähler; Polling erweitert die 16 Bit. [SH7604-Handbuch, §11.2–11.3](https://antime.kapsi.fi/sega/files/sh7604.pdf#page=318). Innerhalb eines Messabschnitts darf zwischen Abfragen kein voller Überlauf vergehen. Abfragen erfolgen je Quelldreieck, Rasterzeile und Warteiteration; ein einzelner solcher Abschnitt muss deutlich unter ca. 0,36 s bleiben. Dieser obere Abstand ist noch nicht auf Hardware nachgewiesen.

VDP-VBlank wird unabhängig vom 68000 gezählt, mit Seqlock an SH2 übertragen. Vor Leistungsfreigabe anhand eines längeren Videoausschnitts prüfen, dass der Zähler ungefähr 50 Schritte/s zählt und keine VBlanks auslässt. FRT muss vor allem von Null verschiedene, reproduzierbare Delta-Werte liefern. Anschließend Ticks mit VBlank-Zeitraum/CPU-Takt kalibrieren. Auf Fotos Nullwerte als **Timer nicht qualifiziert** markieren. Der verwendete PicoDrive liefert FRT=0; das ist kein Hardwarebefund.

## Automatische Matrix und Fotos

12. Gewünschte Szene und unveränderte Startkamera wählen, Start drücken. Die Folge läuft **1.440 Fälle**: 4 Profile × 6 Lasten × 3 CPU-Modi × 2 Quellen × 5 Arbeitslasten × 2 Overdraw-Verteilungen. Je Fall zwei Aufwärmframes und acht Messframes. Die Laufzeit hängt stark von der realen Geschwindigkeit ab; die vollständige Folge kann lange dauern. Start setzt die Folge zurück. Kamera und Menüünderungen bleiben während der Automatik aus.
13. Die Reihenfolge ist deterministisch. Sie beginnt mit HIGH/100/SINGLE/ROM/FLAT/Overdraw1. Workloads: Flat, eine Textur, viele Texturen, Sprites, Kombination. Overdraw4 wiederholt das erste Viertel der ausgewählten Dreiecke beziehungsweise überlagert die Sprites zentral. Es ist eine kontrollierte konzentrierte Last, kein Nachweis eines exakt vierfachen Pixel-Overdraws jedes Originalausschnitts.
14. Nach Abschluss erscheint `AUTO COMPLETE RESULTS FROZEN` vor schwarzem Hintergrund. Links/Rechts wählen alle Fälle; Start verlässt die Ansicht. Jeden relevanten Fall mit Szenenname, Profil, CPU-Modus, Quelle, Last, Arbeitslast, Overdraw und Case-ID fotografieren. Die Ergebnisse bleiben nur bis Reset/Ausschalten erhalten. Es gibt keinen SD-/SRAM-Export.
15. Besonders vergleichen: gleiche Last mit drei CPU-Modi; ROM gegen SDRAM; wenige gegen viele Materialwechsel; Sprite-/Kombinationslast; große gegen kleine Renderfläche. Alle fünf privaten Szenen separat durchlaufen; keine synthetischen Zahlen als Originalspielmessung übernehmen.

Leeres Erfassungsblatt und eindeutige Fallauflösung:

```sh
python3 tools/phase1a_benchmarks.py --sheet build/phase1a/hardware-capture.csv
python3 tools/phase1a_benchmarks.py --case 1439
```

## Bedeutung und Auswertung

| Anzeige | Interpretation |
|---|---|
| FPS X100 | `5000 × Messframes / VBlank-Summe`; 2500 = 25 FPS, 2000 = 20 FPS |
| VBLANKS / MIN / MAX | Summe und min./max. Präsentationsabstand innerhalb dieses Falls |
| FRAME FRT TICKS | Summe vom Clear bis zum fertigen Flip; Eingabe und HUD außerhalb |
| TRANSFORM SORT TICKS | Vorbereitung einschließlich Clip, Sort und ggf. Worker-Warten/Merge |
| RASTER TICKS | Polygonraster plus Sprites und ggf. Raster-Worker-Warten |
| SYNC WAIT TICKS | beobachtete Master-Wartezeit auf Worker; **Teilmenge** der Phasenzeiten |
| VERTEX CORNERS | tatsächlich transformierte Dreiecksecken, einschließlich wiederholter Last; kein Unique-Vertex-Cache |
| DRAW CALLS ACROSS CPUS | Zahl vorbereiteter Front-/Clipdreiecke einmal pro Frame; trotz historischem HUD-Label keine Doppelzählung der Bildhälften |
| PIXEL WRITES | nicht transparente Pixelwrites einschließlich Überschreibung; keine endgültig sichtbaren Pixel |
| TEXTURE SWITCHES | Materialwechsel der Rasterpässe; bei zwei Bildhälften CPU-lokal addiert |
| CACHE HIGH WATER | höchste Allokation des linearen Szenencaches seit Boot; statische Gesamtbelegung siehe Linkermap |

Durchschnittliche Framezeit aus VBlank: `20 ms × VBlank-Summe / Frames`; Minimum/Maximum analog. FRT-Zeit erst nach Kalibration in ms umrechnen: `Ticks × 128 × 1000 / tatsächlicher SH2-Takt`. Die Summen sind keine Einzel-Frame-Perzentile. HUD-Kosten und Szenenladen werden nicht mitgemessen. Die interaktive Gesamtrate kann daher niedriger sein. Profil-/Quellenwechsel liegen vor der Aufwärmphase.

Bus-/ROM-Stallzyklen lassen sich im aktuellen Prototyp **nicht separat messen**. `BUS WAIT UNKNOWN` ist absichtlich kein Nullwert. Für die spätere Untersuchung kontrollierte ROM/SDRAM-A/B-Differenzen oder externe Busmessung verwenden; Differenzen nicht automatisch als reine Buszeit bezeichnen. Stacks sind fest reserviert und bewacht, ihr dynamischer Höchstverbrauch wird noch nicht erfasst.

25 FPS ist das Ziel, 20 FPS eine vorläufige Untergrenze. Erst nach bestandener Timer-/VBlank-Qualifikation und wiederholten Hardwareläufen pro relevantem Fall PASS vergeben. Momentan stehen alle FPS-/Zeit-/Busmessungen auf **unbekannt**.

## Fehleranzeige

Rotes Bild: acht weiße Binärbalken, höchstes Bit links, kodieren den Fehler. `COMM10 = 0xE000 | Code` für externe Diagnose. 10–12: 68000-Kommandodienst; 13–15: VDP/Flip; 20: Listen-/Cacheguard; 21: Stackguard; 22: Worker-Timeout; 23: zu viele Texturen; 24: Cache voll/Quelle ungültig; 25: Slave-Clipkapazität; 26: Master-Geometrie-/Clipfehler; 27: Slave startet nicht. CPU-Ausnahmen halten unmittelbar an und können ohne roten Bildschirm erscheinen. Fehlerfoto samt Hash aufbewahren; nicht durch Lastreduktion stillschweigend als PASS umdeklarieren.

## Nächste Optimierungen nach Hardwarelauf

Zuerst Pixelkosten und Overdraw senken: engere Scanline-Spans statt ganzer Bounding-Box, spezialisierte Flat-/4-bpp-/8-bpp-Schleifen, Material-Lichttabellen wiederverwenden. Danach echte kleinere Mips und bessere profilbezogene Paletten, geometrisch kalibrierte Kameraausschnitte und konservative Sichtzellen. Wiederholt transformierte Vertices deduplizieren. Gecachte, unveränderliche SDRAM-Snapshots mit gezielter Leserinvalidierung gegen das konservative cache-through-Modell messen. Bei Zeilenaufteilung ungleiche Rasterlast durch Streifen/Kacheln ausgleichen, jeweils mit pixelgleichen Vergleichsbildern. Die CPU-Verteilung erst anhand der gemessenen Anteile wählen; Polygonreduktion und Erweiterungs-RAM bleiben nachgeordnet.
