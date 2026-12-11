# Phase 1A – Native 32X Rendering Prototype

Stand: **11. Dezember 2026**. Der native Rendering- und Diagnosecode ist implementiert, beide CPU-Zielbuilds laufen durch, synthetische und private Original-ROMs sind lokal erzeugt. **Die Hardwareabnahme bleibt offen. Kein Boot-PASS für EverDrive V1 FW7/OS9 und kein 20-/25-FPS-Nachweis werden behauptet.**

## Ausgangsstand und erledigte Konvertierung

Phase 0 und 0B wurden anhand vorhandener Berichte, Parser, Manifest-Hashes und Tests geprüft. Die damaligen Disc-/Matching-/Laufzeitanalysen wurden nicht erneut ausgeführt. Phase 0C war im Repository weder als Abschlussbericht noch als nativer Assetpfad vorhanden. Die für diesen Prototyp nötige Ergänzung übernimmt `tools/phase1a_assets.py`: vorhandene GAM-Dekodierung und WMD-Strukturprüfung, begrenzte räumliche Polygonwahl, Original-Quadzerlegung, rekonstruierte VRAM-Uploads und CLUTs, gemeinsame reduzierte Texturseiten und SH2-lesbare C-Initialisierer. Dies ist ein gezielter Zielkonverter, keine vollständige Phase-0C-/Gebietsportierung.

MAIN0 wird gegen PAL **SCES-01330 Rev. 0** geprüft, jede Quelldatei gegen die Phase-0-SHA-256-Metadaten. Keine Kollisionsdatei wird geschrieben oder vereinfacht. Der Renderer lädt keine WHM-Kollision und enthält keine Spiellogik.

| Szene | gespeicherte Quellpolygone im ausgewählten Bankbestand | ausgewählt | Zieldreiecke | Originaltexturen | Cachebytes inkl. Marker |
|---|---:|---:|---:|---:|---:|
| AREA00/1 | 3.721 | 250 | 461 | 10 | 5.248 |
| AREA06/1 | 6.910 | 250 | 399 | 7 | 3.712 |
| AREA09/1 | 4.124 | 250 | 470 | 6 | 3.200 |
| AREA03/5 | 5.062 | 250 | 475 | 5 | 2.688 |
| AREA09/2 | 13 | 13 | 23 | 2 | 1.152 |

Gruppe bedeutet wie in Phase 0B Loadergruppe, nicht Debugsection. AREA09/2 besitzt keinen statischen WMD-Raumbestand: gezeigt werden Modelle der Abschnittsbank ohne originale Instanzplatzierung. Zahlen sind Ressourcenbestände und Konverterausgaben, keine sichtbaren Polygone eines Originalframes.

Alle ausgewählten texturierten Materialien konnten rekonstruiert werden: **0 Ersatzmaterial-Polygone, 0 fehlende abgefragte VRAM-Wörter**. Texturen auf 32×32 und RGB332, überwiegend 4 bpp, reduziert; UV-Grenzen werden je Page/CLUT zusammengefasst. WHM bleibt unverändert. Weggelassen: übrige Geometrie, originale Kamera, Actorplatzierung, Animation, Events, Audio, Semitransparenz, Texture-Windows und Originalspritekonvertierung. Ein transparenter synthetischer Marker dient als Spritegegenprobe. [Vollständige Konvertermetadaten und Quellenhashes](phase1a/conversion.json).

Zusätzlich: 1.000 künstliche Dreiecke mit zwei Tiefenlagen, 4-bpp-Checker/Ring und 8-bpp-Farbverlauf. Diese synthetischen Inhalte sind unter CC0-1.0 frei veröffentlichbar. Originalableitungen bleiben ausschließlich in ignorierten lokalen Buildverzeichnissen.

## Implementierter Umfang

| Anforderung | Ergebnis / Grenze |
|---|---|
| Festkomma, 3D, Perspektive | nativer C-Kern, Q0/Q8.8/Q1.14, begrenzte Diagnosekamera |
| Frustum, Backface, Clipping | sechs Ebenen, interpolierte Clip-UVs, kontrollierte Kapazitätsgrenze |
| Sortierung | begrenzter Heapsort, gleiche Tiefen CPU-unabhängig deterministisch |
| Texturen / Sprites | affine 4-/8-bpp-Texturen, transparente skalierte 2D-Sprites |
| Beleuchtung | statischer Flächenfaktor, vorbereitete Pixel-Lichttabelle |
| Profile | HIGH 320×224/256, MEDIUM 256×224/256, LOW 256×192/128, MINIMUM 256×160/64 |
| Doppelpuffer | packed-pixel 320×224, beide Linientabellen initialisiert, Präsentation nach Worker-ACK |
| CPU-Vergleich | SINGLE, Dual-Zeilenraster, Dual-Transformation mit Single-Raster |
| Ressourcen | direkte ROM-Leser und expliziter SDRAM-Cache; CD/RAM-Transportverträge ohne Hardwarezugriff |
| Diagnose | VDP-HUD, 6-Tasten-Pad, Menü, Kamera, Arbeitslasten, Quellen-/CPU-Vergleich |
| Benchmarks | 100/250/400/500/750/1.000, 1.440 automatische Fälle je ausgewählter Szene, eingefrorene blätterbare Ergebnisse |
| Stabilität | feste Allokation, Linkergates, Stack-/Cache-/Listenwächter, Fehlerbalken, Boot-Repeated-Reloads |

Profile reduzieren die effektive Texturabtastung, nicht den gespeicherten Cachebestand. HIGH benutzt bereits reduzierte Originaltexturen. Painter-Sortierung ersetzt keinen Z-Buffer; affine Verzerrung, überkreuzte Flächen und vereinfachte Palette sind bekannte Grenzen. Single/Dual teilen sich ROM-, SDRAM- und Framebufferbandbreite. Kein automatischer Faktor-2-Gewinn.

## Tatsächliche Builds und Speicher

| Artefakt | Byte | SHA-256 |
|---|---:|---|
| synthetische Diagnose-ROM | 57.344 | `332946d48d6167ce2999442630bfcd57f6347357e1204e64e6f200296585ffcf` |
| private Diagnose-ROM mit Originalausschnitten | 131.072 | `5b5d975858421dfaff913b4cad2f6194a00dc753aaee7b7872a6138be77fcc2d` |

Lokal unter `build/phase1a/synthetic/` beziehungsweise `build/phase1a/original-private/`, jeweils `tombi-phase1a.32x`, zwei ELFs, zwei echte Linkermaps, `SHA256SUMS`, `assets.json`, `build.json`. **4-MiB-Gate bestanden.** SH2 GCC 14.2.0, m68k GCC 16.2.0. Zwei gleiche Builds liefern byteidentische ROMs, ELFs, Maps und Asset-C-Dateien. [Nachweis](phase1a/reproducibility.json), [alle Buildhashes](phase1a/builds.json).

Gelinkter SH2-Code/Daten/BSS **216.224 Byte**, zwei Stackreservierungen zusammen **32.768 Byte**, verbleibend **13.152 Byte** von 256 KiB. Je Framebuffer 72.192 Byte von 128 KiB. Kein zusätzlicher RAM. [Detailliertes Budget](../docs/PHASE_1A_MEMORY.md), [SH2-Linkermap](phase1a/synthetic-sh2.map), [68000-Linkermap](phase1a/synthetic-md.map).

Bootbasis: attribuierter [Marsdev/Chilly-Willy-Startup](https://github.com/andwn/marsdev/tree/3318d3f39823154b24ce48bfa5d8fe6e3f6cde3f/examples/32x-skeleton). Bekannte Slavefreigabe nach Initializer korrigiert, RAM-Code/Stacks neu gelinkt, 68000-Kopiergrenzen korrigiert, Reset-Kopierer im ROM und vollständige Resetkopie. Der Standard-Initialisierungsblock bleibt unverändert. Ein bereits für diesen konkreten nativen Betrieb qualifizierter V1-FW7/OS9-Pfad war lokal nicht belegt; auch die separate RAM-Diagnose weist diese native Qualifikation als offen aus. Keine Übernahme ihrer unqualifizierten Mapperzugriffe.

## Validierung und Messgrenzen

**96 automatisierte Tests bestanden.** Der neue C-Test läuft mit AddressSanitizer und UBSan. Geprüft: sechs Frustumseiten, Near-Clipping, Backface-/Nullflächen, Listenüberlauf, Bank-/Alignment-/Boundsfehler, nicht verfügbare CD/RAM-Backends, Cacheüberlauf einschließlich Integer-Wrap, 2.000 Freigabe-/Ladezyklen, transparente 4-bpp-Sprites, 4-/8-bpp-Szenen, vier Profile, Sortierung und eindeutige Benchmarkfälle. Alle alten Tests bleiben grün.

**24 private Original-/synthetische Hostfälle** mit identischem Renderer bestehen: sechs Szenen × vier Profile. ROM-/SDRAM-Bilder, getrennte Zeilenrasterung und getrennte Transformation sind jeweils bytegleich zur Single-Referenz. Das ist Funktionsprüfung auf dem Host, keine SH2-Bandbreitenmessung.

PicoDrive-Smoke-Tests erreichen synthetisches HUD, Slave-Ready, beide Dual-Modi, SDRAM-Quellenwahl und AREA00 G1. Ein Reset kehrt zur Vorschau zurück. Die Automatik lief bis mindestens Fall 23; **nicht alle 1.440 Fälle und die abschließende Pagination wurden Ende-zu-Ende ausgeführt**. Der konkrete Emulator emuliert FRT nicht; seine Null-Timerwerte und FPS-Anzeigen sind ausschließlich Emulationsdaten und werden hier nicht als Hardwareleistung aufgeführt. [Validierungsmetadaten](phase1a/VALIDATION.json).

**Echte Hardware: noch keine Messungen.** FPS, Framezeiten, VBlank-Abstände, Transform-/Rasterzeit, Buswartezeit und Stabilitäts-PASS stehen aus. Die Messinstrumentierung liefert Frame-/Phasensummen und VBlank-Min/Max; separate Busstallzyklen und dynamische Stack-Peaks bleiben unbekannt. Instrumentierungsaufwand ist eingeschlossen, HUD-/Eingabeaufwand außerhalb des Renderintervalls. FRT muss vor Umrechnung in Millisekunden auf Hardware kalibriert werden.

Repository-Prüfung: keine geschützten Assets als Git-Kandidaten, alle privaten Ordner ignoriert. Keine Originaldaten hochgeladen, keine Commits/Pushes durchgeführt. Firmware und OS unverändert.

## Nächster konkreter Schritt

Zuerst die synthetische ROM mit unverändertem EverDrive V1 FW7/OS9 kalt starten, Boot/Controller/Flips prüfen und Timer/VBlank qualifizieren. Danach Profile, beide Quellen und CPU-Modi vergleichen; erst anschließend private Originalausschnitte und die automatische Matrix ausführen. **Vollständige Schrittfolge, Fotoanleitung und Fehlercodes: [HARDWARE_TEST_PHASE_1A](../docs/HARDWARE_TEST_PHASE_1A.md).**

Nach den Messungen: engere Rasterspans, spezialisierte Pixelpfade, wiederverwendete Lichttabellen, echte kleinere Textur-Mips und reduzierte Overdrawflächen priorisieren. Anschließend Vertexwiederverwendung und gemessene Cache-/CPU-Aufteilung. Polygonreduktion und RAM-Erweiterung bleiben optional. Die Softwaregrundlage dieser Phase ist vorhanden; die Hardware-Abschlusskriterien bleiben bis zum dokumentierten Lauf offen.
