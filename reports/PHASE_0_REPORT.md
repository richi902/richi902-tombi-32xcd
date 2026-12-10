# Phase 0 – Tombi! PAL auf Sega 32X + Mega-CD

Stand: **10. Dezember 2026**. Die statische Analyse, Werkzeuge und Planungsdokumente liegen vor. **Die vollständige Phase-0-Abnahme bleibt offen**, weil reales gleichzeitiges Laufzeitmaximum, vollständige Übergangs-/Eventabdeckung und Zielhardwareleistung noch nicht nachgewiesen sind. Phase 1 wurde nicht begonnen.

## Ergebnis und Empfehlung

Die Quellenbasis ist wesentlich brauchbarer als eine bloße Sammlung unbenannter MIPS-Fragmente: Das primäre Projekt enthält matching C, einen nativen Port, einen Software-Rasterizer und ein eigenes Profil für die tatsächlich vorhandene PAL-Rev.-0-Disc. Das ist eine tragfähige semantische Forschungsgrundlage. Es ist kein vorhandener Sega-Port; der eigene unabhängige Matching-/Referenzbuild wurde noch nicht ausgeführt.

**Geschätzte Empfehlung:** zunächst die Hybridarchitektur mit einem höchstens 4.194.304 B großen 32X-Modul und echtem Mega-CD als Versuchskandidat auswerten. Vorbereitete statische Geometrie/Sichtbarkeit (B), abschnittsweise Hintergrund-/VDP-Unterstützung (C/D) und 8-bpp-Ausgabe versprechen den größten Planungsspielraum. Reine 32XCD bleibt eine notwendige Gegenprobe. CPU-Aufteilung und endgültiger Grafikansatz bleiben offen. Weder 25 FPS noch die vorläufige Untergrenze 20 FPS sind bereits belegt.

## Originaldisc und Quellensnapshots

| Befund | Ergebnis | Art |
|---|---|---|
| Eingabe | `original/TOMBI.CUE` + `TOMBI.BIN`, ein MODE2/2352-Track, 209.314 Sektoren | gemessen |
| Trägergröße | 492.306.528 B | gemessen |
| Boot-ID | `SCES_013.30` | gemessen |
| Revision / Region | PAL Europa, Rev. 0; MAIN0-SHA-1 passt exakt zum Rev.-0-Profil | berechnet aus gemessenen Hashes und fixierten Quellen |
| Sprachset der .30-Auswahl | Englisch, Französisch, Deutsch, Italienisch, Niederländisch; neun Varianten auf Disc gespeichert | quellenbasiert/berechnet; tatsächliche Menü-/Übersetzungsvollständigkeit nicht ausgeführt |
| BIN SHA-1 | `48833672d22ddbafe8c3e904dd3aa013a280e1ee` | gemessen; sekundärer Redump-Katalog stimmt überein |
| BIN SHA-256 | `d920efaf4ab79418c6c6907e94ecea2fa0ad12d64e2b4050f94dda077e1f5f45` | gemessen |
| MAIN0 SHA-1 | `118459cef9b3747f57b13a498c475ffb8ab512ec` | gemessen |
| ISO-Dateien / logische Dateibytes | 2.287 / 426.091.607 B | gemessen / berechnet |
| Gebietsverzeichnisse | AREA00 bis AREA19; AREA15 ist ein Sonderfall mit Ereignisskripten ohne eigenen Gebietsloader | gemessen / Quellenbefund |
| XA/STR | 30 Dateien mit Form-2-Sektoren; 13.443 Form-2-Sektoren | gemessen |

Die 1997er Spielbezeichnung ist kein Builddatum dieser europäischen Disc; die Referenz ordnet MAIN0 dem 31. Juli 1998 zu. Träger-/CUE-/Dateiprüfsummen und vollständige Dateiliste: [disc.json](disc/disc.json), [files.csv](disc/files.csv). Hashvergleich bestätigt Bytegleichheit mit einem Katalogeintrag, keine physische Disc-Authentizität; EDC/ECC wurde nicht geprüft.

Alle angegebenen Referenzen waren verfügbar. Der Zielserver zeigte ein leeres Repository; lokal wurde ein Repository mit passender `origin` eingerichtet, ohne Commit oder Upload.

| Referenz | untersuchter Commit | Nutzbarkeit und Grenze |
|---|---|---|
| Tombi-Decomp | `354570dd193441a81a77d1f9b83fe32743942b02` | Hauptreferenz; MIT mit Drittquellenhinweisen; Rev.-0-Ziel und Renderer vorhanden; Upstream-Matchingzahlen nicht unabhängig nachgebaut |
| psx_tomba | `a95a0de582e6fa2410ada43e1b6218f7b5870d12` | zweite PAL-Referenz mit passenden Hashkonfigurationen; README nennt MIT, Lizenzdatei fehlt im untersuchten Baum |
| TombaRecomp | `f9b9ba25271726b8e4de8d6a9f04e5b334568f53` | Recompilation-/Laufzeitreferenz; PolyForm Noncommercial, Submodule gesondert; kein direkter SH2-Port |

Details: [SOURCE_ANALYSIS](../docs/SOURCE_ANALYSIS.md), [LICENSES_AND_SOURCES](../docs/LICENSES_AND_SOURCES.md), [maschinenlesbarer Audit](sources.json). Der primäre Checkout enthält einen macOS-Case-Konflikt; der Audit zählt den vollständigen Git-Objektbaum. Ein veralteter Extraktor-Kommentar widerspricht dem neueren Rev.-0-Portprofil und wird nicht als aktueller Projektstatus übernommen.

## Vollständiger Dateibestand und Ressourcenextreme

Alle 20 Verzeichnisse wurden erfasst, alle **816 GAM-Container** erfolgreich dekodiert. Die neun ausführbaren Varianten liefern neun gegen lokale LBA/Größen geprüfte CD-Dateitabellen mit je 1.119 Einträgen. Insgesamt wurden **17.199 Laderecords in 2.232 Gruppen** gelesen; die implementierten Strukturdecoder melden **null Fehler**. Für Index 0 validieren 227 WMD-, 334 SPR-, 123 WHM- und 63 WPP-Familienblöcke. Das bestätigt bekannte Strukturen, nicht sämtliche Semantik und Laufzeitabhängigkeiten.

| Extremfall | Wert | Bedeutung und Art |
|---|---:|---|
| Größter gespeicherter Gebiets-Dateibestand | AREA19: 8.895.405 B | Dateisumme; berechnet, enthält Sprach-/Overlayvarianten |
| Größte Geometriegruppe | AREA06/Gruppe 1: 327.132 B WMD | validierte Ressourcenschnitte; gemessen/berechnet |
| Größter Gruppen-Polygonbestand | AREA06/1: 6.910 Polygone, 25.046 Vertexecken | gespeicherte Modelle; keine pro Frame sichtbare Menge |
| Eindeutige Koordinaten dieser Gruppe | 5.819, je WMD-Block dedupliziert und über Blöcke summiert | berechnet; kein globaler indexierter Vertexpool |
| Weitere polygonreiche Gruppen | AREA09/1: 5.521; AREA03/5: 5.329 | gespeicherte Polygone; berechnet |
| Größte expandierte Quellen einer Gruppe | AREA05/1 und /3: 1.218.500 B | GAM-expandierte Container, kein Runtime-Peak |
| Größte Basis+Abschnitt-Schnittsumme ohne GRPX | AREA00/1–3: 1.065.088 B | additive statische Ressourcen, Lebenszeiten unbekannt |
| Größte Basis+Abschnitt-VRAM-Uploadsumme | AREA09/2: 688.128 B | Uploadvolumen, kein eindeutiger gleichzeitig belegter Atlas |
| Größter einzelner GAM-Container | AREA05/B000.GAM: 221.467 B gespeichert → 360.448 B | gemessen; innerhalb des Containers weitere Formatstufen möglich |

Über die **134 Abschnitte** der 19 eigenständigen Ladegebiete (Index 0, ohne Basis-/Systemgruppen) beträgt die mittlere WMD-Schnittsumme 60.957,88 B, der Median 13.834 B und das Maximum 327.132 B. Die Abschnitte werden gleich gewichtet; das ist kein zeitgewichteter Gameplay-Mittelwert. [Verteilung und Eingabehashes](resource_pressure.json).

[Gebietstabelle](resources/RESOURCE_REPORT.md), [areas.csv](resources/areas.csv), [alle Dateicontainer](resources/assets.csv), [Ladeabhängigkeiten](resources/load_groups.csv), [Detailblöcke](resources/resource_blocks.csv) und [Decoderfehlerdatei](resources/errors.csv) sind reproduzierbar. Textur-Uploads, Palettenreferenzen, SPR-Frames, WPP-Pixeldimensionen und WHM-Grenzen stehen in den Detailmetadaten. Tatsächliche Animationsbindungen, aktive Ereignis-/Objektmengen und Laufzeit-Peaks bleiben unbekannt.

Zusätzlich sind **322 Kamera-/Ausgangstabellenrecords** gelesen und pro Gebiet als [Zielkandidaten](transitions/TRANSITION_REPORT.md) ausgewiesen. Dies ist ein Teilgraph: AREA13/1, AREA15, Sondertüren, Skriptreisen, Bedingungen und tatsächliche Erreichbarkeit bleiben offen. AREA18/0 enthält einen Zielkandidaten AREA01/5 außerhalb der statisch erfassten Loaderabschnitte; er ist ausdrücklich ungeklärt.

## Architektur, Rendering und Speicher

Physisch getrennte Budgets liegen für SDRAM, beide Framebufferbanken, MD Work RAM/VRAM, CD Program/Word/PCM RAM, Z80-RAM und ROM vor. [MEMORY_BUDGET](../docs/MEMORY_BUDGET.md) enthält konkrete geschätzte Code-, Stack-, Heap-, Logik-, Geometrie-, Textur-, Animations-, Renderlisten-, Transfer-, Dekompressions-, Audio- und Reserveanteile. [JSON](memory_budget.json) und [CSV](memory_budget.csv) sind maschinell prüfbar.

Der geschätzte Hybrid-Stressrahmen reserviert 40 KiB Geometrie in SDRAM. Gegen 327.132 B Original-WMD ergibt das **berechnet Faktor 7,99** für Layoutreduktion, Auswahl oder Chunking; dieser Faktor wurde noch nicht durch einen Konverter erreicht. Geometrie allein übersteigt den gesamten SDRAM-Pool um 64.988 B. Andere Pools sind getrennte Transport-/Verarbeitungsbereiche und keine automatisch direkt adressierbare SH2-Erweiterung.

Die reine CD-Variante benötigt Codehaltung in RAM. Unter den ausdrücklich geschätzten Codeannahmen überschreitet ihr Stressentwurf SDRAM um 24 KiB und Program RAM um 48 KiB. Das ist ein sensitivitätszeigendes Szenario, kein gemessener Ausschluss der CD-only-Architektur. Echte Linkermaps können das Ergebnis ändern.

**Berechnet:** Jede Framebufferbank hat 131.072 B. 320×224×8 bpp einschließlich 512-B-Zeilentabelle benötigt 72.192 B und passt. 16 bpp benötigt 143.872 B und überschreitet jede Bank um 12.800 B. Der vorhandene PS1-Software-Renderer hält allein 1.048.576 B VRAM-Abbild; unveränderte Übernahme passt nicht.

[RENDERING_ANALYSIS](../docs/RENDERING_ANALYSIS.md) bewertet A–D einschließlich Kamera, Tiefe, Verdeckung, Blending, Gouraud/Licht, Texturemapping, Sortierung, Clipping und Parallaxe. [HARDWARE_ARCHITECTURE](../docs/HARDWARE_ARCHITECTURE.md) und [CPU_DISTRIBUTION](../docs/CPU_DISTRIBUTION.md) behandeln ROM-Arbitration, nicht kohärente SH2-Caches, Word-RAM-Modi, CDC/FIFO/VDP-DMA und Kandidaten für beide 68000. Eine finale Zuordnung oder Bildratenzusage wäre ohne Messung unbegründet.

## Audio und Speicherung

Alle **52 WVD-Dateien**, **83 VAB-Banken** und **36 SEQ-Header** sind ohne Strukturfehler erfasst: 835 nichtleere Samplevorkommen, 353 unterschiedliche Sample-Hashes. Die größte Bank enthält **205.632 B ADPCM**; deren 8-Bit-Mono-PCM-Allokationskapazität vor Endmarkern/Resampling beträgt **berechnet 359.856 B**. Das ist kein gemessener aktiver Samplebedarf. [Audio-Metadaten](audio/summary.json). Zusätzlich verbinden 52 verifizierte MAIN0-Sound-Loadsets 130 statische Selektorzeilen mit konkreten [gebietsbezogenen WVD-/SEQ-Kandidaten](audio/area_dependencies.csv). AREA15 und hintere Selektorgrenzen von AREA11/AREA17 bleiben offen; Kandidaten werden nicht als gleichzeitiger Speicherbestand addiert.

XA-Audiosubheader der Filme zeigen 37.800 Hz, 4 Bit, Stereo. Wellenformen und vollständige Filmframes wurden nicht dekodiert. CDDA, PCM, FM/PSG und PWM sind einschließlich Disc-Konflikten verglichen. Vorläufig CDDA für weitgehend unveränderliche Musik und PCM für Effekte/Sprache; Entscheidung erst nach Streaming-/Gleichzeitigkeitsanalyse.

Der Referenzcode beschreibt 2.440 B GAME-Payload innerhalb eines 3.072-B-PS1-Saves. Ein kanonischer Sega-Slot mit eigenem Header erscheint kapazitiv möglich; freie BIOS-Blöcke, Slotzahl und Stromausfallsicherheit bleiben offen. Details: [AUDIO_ANALYSIS](../docs/AUDIO_ANALYSIS.md).

## Abnahmekriterien und offene Nachweise

| Kriterium | Tatsächlicher Stand |
|---|---|
| Quellcodebasis überprüft | erfüllt für Verfügbarkeit, Commitbestand, Revisionen, Lizenzen und Subsystemzuordnung; eigener Matchingbuild offen |
| Verfügbare Originalressourcen systematisch analysiert | Dateibestand vollständig, bekannte Strukturen systematisch geprüft; Dynamik/Bindungen/Übergangsvollständigkeit teilweise offen |
| Größte Speicher-/Performancerisiken identifiziert | erfüllt; statische Extreme belegt, tatsächliche Fragments-/CPU-Kosten unbekannt |
| Mindestens zwei Architekturen verglichen | erfüllt: Modul+CD gegenüber CD-only; A–D separat bewertet |
| Nachvollziehbares Worst-Case-Speicherbudget | Kapazitäts-/Stressmodell und reale statische Extreme vorhanden; **echter gleichzeitig belegter Runtime-Worst-Case offen** |
| Begründete Empfehlung Phase 1 | vorhanden mit expliziten Entscheidungstoren; noch keine Freigabe |
| Werkzeuge getestet | [VALIDATION.md](VALIDATION.md); synthetische Tests und vollständige lokale Analyseläufe |
| Keine geschützten Originaldaten in Git | Ignore-Regeln vor Extraktion gesetzt; [Repository-Prüfung](REPOSITORY_SAFETY.json); kein Commit/Upload |

Für die vollständige Abnahme fehlen versionsgebundene Lader-/Allocator-/Stacktraces durch alle relevanten Abschnitte und Eventzustände, dynamische Ressourcenbindungen und ein belastbarer Ziel-Benchmark. Modell-/Firmwaredaten des EverDrive fehlen ebenfalls. Diese Größen werden nicht durch Schätzungen ersetzt.

Nächste Schritte und Messbedingungen: [IMPLEMENTATION_ROADMAP](../docs/IMPLEMENTATION_ROADMAP.md). Priorisierte Risiken: [RISK_REGISTER](../docs/RISK_REGISTER.md). Reproduktion: [BUILD_AND_ANALYSIS](../docs/BUILD_AND_ANALYSIS.md). Keine vollständige Portierung oder Rendererimplementierung wurde begonnen.
