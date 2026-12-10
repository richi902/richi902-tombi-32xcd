# Prozessoraufteilung und PAL-Timing

**Status: geschätzte Versuchsanordnung, keine endgültige Aufteilung.** Die Laufzeit einzelner originaler Systeme auf 68000/SH2 ist unbekannt. Gemeinsame C-Algorithmen bedeuten keine unverändert binär nutzbaren MIPS-Routinen.

| Einheit | Kandidatenaufgabe | Grenze / zu messender Nachweis |
|---|---|---|
| Master SH2 | Sichtbarkeit, Transformation, Clipping, Sortierung, Renderjobs; Rest-Logik falls nötig | CPU-Zeit, Cacheverhalten und SDRAM-Bandbreite |
| Slave SH2 | Rasterisieren disjunkter Bildstreifen/Jobs | kein privater Framebuffer; gemeinsame Busse; Lastverteilung |
| Main 68000 | Eingabe, VDP, 32X-FIFO, Word-RAM-Handshakes; kleine kritische Logik optional | ~7,6 MHz PAL, Transferkopieren konkurriert mit Logik |
| Sub 68000 | CDC/Dateien, Dekompression, PCM-Steuerung; Event/AI/Kollision als Experiment | 12,5 MHz nominell; Disc-/Audio-Interrupts dürfen nicht verhungern |
| Z80 | kleiner YM2612/PSG-Treiber optional | 8 KiB Z80-RAM; keine allgemeine Spiel-CPU |
| Mega-CD Graphics ASIC | geeignete 2D-Stempel/Rotation/Skalierung optional | kein GTE-Ersatz, keine allgemeine 3D-Texturpipeline; Word-RAM-Besitz und Transfers |
| Mega-CD PCM | konvertierte Effekte/Sprache | 8 Stimmen und 64-KiB-Pool; keine PS1-SPU-ADPCM-Direktwiedergabe |
| MD VDP | HUD, Kachelhintergründe, passende Sprites und Parallaxe | VRAM, Palette, Sprite-/Scanlinegrenzen und VBlank-DMA |

Hardwarezuordnung: [Genesis Technical Overview](https://segaretro.org/images/1/18/GenesisTechnicalOverview.pdf#page=2), [Mega-CD Hardware Manual, Rotation/Scaling und PCM-Anhang](https://segaretro.org/images/5/51/Mega-CD_Hardware_Manual.pdf#page=42). Die geschätzten Aufgaben darüber sind Projektentwurf.

## Logik auslagern

AI, Kollision, Events und Spielerphysik bilden einen eng gekoppelten Simulationszustand. Ein erster Versuch sollte diese zusammen auf einem Besitzer halten, statt für jede Kollision Nachrichten zu versenden. Sub-68000 ist dafür ein Kandidat mit größerem lokalem RAM; Main-68000 ist bereits durch FIFO/VDP/I/O belastet. Ob Sub zusätzlich zur I/O-Pipeline genug Zeit hat, ist unbekannt. Die Aussage „beide 68000 übernehmen die gesamte Logik, SH2 nur Grafik“ ist noch nicht belastbar.

Zwei messbare Aufteilungen: **L1:** Sub besitzt komplette Simulation, Main übermittelt Eingabe und Render-Snapshot. **L2:** Master SH2 besitzt Simulation, Sub nur I/O/Dekompression/Audio; beide SH2 teilen Renderarbeit. L1 spart SH2-Rechenzeit nur, wenn Serialisierung, Handshakes und spätes Snapshot-Eintreffen weniger kosten als die entfallene Arbeit. Originale Pointer/Overlayadressen dürfen nicht über Prozessorgrenzen gereicht werden.

## Nachrichtenvertrag (Entwurf)

Festbreite Felder (`u16/u32/s16/s32`), Ressourcen-IDs und Offsets statt nativer Pointer; Schema-Version, Tick-ID, Sequenz, Länge und Prüfsumme. 68000 und Ziel-SH2 verwenden Big Endian, PS1-Daten Little Endian; der PC-Konverter schreibt explizite Zielbytes. Z80-Mehrbytezugriffe und Host-C-Strukturpadding werden nie implizit vorausgesetzt.

Je Richtung genau ein Schreiber pro Statuswort. Producer veröffentlicht den fertigen Puffer, Consumer bestätigt die Sequenz erst nach Verwendung. 32-Bit-Nachrichten über 16-Bit-Ports benötigen einen Commit-Zähler, damit keine halb aktualisierten Werte gelesen werden. Interrupt und Steuerwort signalisieren Arbeit, große Payloads gehen über begrenzte Transferpuffer. SH2-Cache-through oder gezieltes Invalidieren/Purgen für geteilte Daten ist erforderlich; `volatile` allein schafft keine Cachekohärenz. [32X Hardware Manual, Master–Slave Communication und 68000–SH2 Communication](https://consolemods.org/wiki/images/e/e9/32X_Hardware_Manual_1994_Sega_text.pdf#page=66).

**Berechnungsbeispiel, keine Messung:** 64 sichtbare Objekte × 32 B Snapshot × 50 Ticks/s = 102.400 B/s Nutzdaten, vor Kamera/Jobs/Protokoll. 128 Objekte × 64 B × 50 = 409.600 B/s. Das ist eine Prüfformel; reale Objektzahlen und Paketgrößen müssen aus allen Gebieten ermittelt werden. Unter 1×-Disc-Rate liegende Busdatenraten beweisen keine genügende Kopierzeit.

## Simulation und Anzeige getrennt takten

Quellenbeobachtung bei `Tombi-Decomp` Commit `354570dd193441a81a77d1f9b83fe32743942b02`: [src/main.c](https://github.com/afsenovilla/Tombi-Decomp/blob/354570dd193441a81a77d1f9b83fe32743942b02/src/main.c#L35) setzt PAL und dispatcht Tasks; die ursprüngliche Task-/VBlank-Steuerung muss erhalten bleiben. `ThreadWaitFrames` ist nicht automatisch ein Renderframe. Ein 25-FPS-Ziel erlaubt keine pauschale Halbierung der Spielgeschwindigkeit. Audiosequenzen nutzen eine weitere Zeitbasis, siehe [AUDIO_ANALYSIS.md](AUDIO_ANALYSIS.md).

**Berechnet bei nominal 50 Hz:** Anzeige alle zwei VBlanks = 25 FPS und 40 ms. 20 FPS sind kein ganzzahliger gleichmäßiger VBlank-Teiler: 2/3-VBlank-Cadence liefert im Mittel 20 FPS mit 40/60-ms-Abständen. „Mindestens 20“ muss deshalb als Messfenster definiert werden; ein hartes Maximum von 50 ms pro angezeigtem Frame wäre damit nicht erfüllt. Für Benchmarks Mittelwert, 95./99. Perzentil, maximale Framezeit und verpasste VBlank-Termine getrennt berichten.

Vorgeschlagener Trace: feste PAL-Eingabesequenzen inklusive Sprung, Ebenenwechsel, Gegnergriff, Event und Gebietsübergang; pro Simulationstick Zustands-Hash und Timer protokollieren. L1/L2 müssen dieselben Hashes liefern. Deadline-Ausreißer werden nicht durch übersprungene Simulationsticks versteckt. Kein solcher Sega-Trace wurde in Phase 0 ausgeführt.
