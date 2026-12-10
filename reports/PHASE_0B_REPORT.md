# Phase 0B – Laufzeit und Geometrie-Machbarkeit

Stand: **10. Dezember 2026**. Ausgangspunkt sind die bestehenden, nicht erneut extrahierten Phase-0-Daten für **SCES-01330 PAL Rev. 0**. Die Untersuchungswerkzeuge, Referenzbuildprüfung, begrenzten Laufzeitbeobachtungen, Geometriekonvertierung, Viewer und Streaming-Simulation sind implementiert und lokal geprüft. **Die vollständige Machbarkeitsabnahme bleibt offen. Eine vollständige Spielportierung und ein 32X-Zielrenderer wurden nicht begonnen.**

## Ergebnis und Empfehlung

**Gemessen:** Alle 26 unabhängig gelinkten PAL-Rev.-0-Programme stimmen bytegenau mit ihren Originaldateien überein. Original-MIPS-Code wurde im profilgebundenen HLE-Interpreter instrumentiert ausgeführt: 5.757 DrawOTag-Tabellen, darunter eine normale New-Game-Controllerfolge und zwölf getrennte künstliche Debug-Testzustände. Der native macOS-ARM64-Portbuild bleibt konkret blockiert. Eingereichte GP0-Polygone und GTE-Transformationen sind beobachtet; endgültiger Pixelbeitrag, vollständige Ressourcen-Lebenszeiten und Hardware-Timing sind unbekannt.

**Berechnet/simuliert:** 227 WMD-Laderecords wurden in drei echten Datenlayouts serialisiert und jeweils byteidentisch zurückgewandelt. 134 Ladegruppen und 329 synthetische Standardzellen sind ausgewertet. Das sichere erste Layout-/Sichtzellenmodell bringt die großen Geometrieabschnitte weiterhin nicht in 32–64 KiB. Für AREA06/1 benötigt das gepackte Gesamtmodell 285.194 B statt 327.132 B; aktive Geometrie mit Nachbar-Prefetch, gespeicherten dynamischen Basisbanken und vollständiger Verwaltung erreicht 342.446 B. Der vorgeschlagene Transform-/Sortierworkspace ist ebenfalls zu groß.

**Geschätzte Empfehlung für Phase 1:** begrenzter Hardware-Messprototyp mit Modul+CD, höchstens 4 MiB ROM, 320×224×8 Bit und 50-Hz-PAL-Ausgabe; 256×224 und reine CD als Gegenproben. Renderziel 25 FPS, vorläufige Untergrenze 20 FPS, Simulationsschritte gemäß Originalsemantik. Keine endgültige CPU-Zuordnung und keine Freigabe zur Vollportierung. Zuerst kamerakalibrierte Auswahl, kleinere Verarbeitungspakete, tatsächliche Textur-/Animations-Liveness und reale Transferkosten nachweisen. [Konkrete Versuche und Entscheidungstore](../docs/IMPLEMENTATION_ROADMAP.md).

## Nachweisarten und Nummerierung

**Gemessen** heißt am lokalen Artefakt oder an tatsächlich ausgeführten HLE-Instruktionen beobachtet; das bezeichnet keine PS1-/32X-Hardwaremessung. **Berechnet** sind Hashvergleiche, Formatgrößen, Summen und Statistiken. **Simuliert** sind künstliche Kamerahüllen, Prefetch, Cache-Lebenszeiten und Transportmodelle. **Geschätzt** sind Zielallokationen, Workspaceformat, Durchsatz und Seekzeiten. **Unbekannt** bleibt jede nicht belegte Größe als JSON `null` oder ausdrücklich offener Text.

`AREA06/1` und die anderen Ressourcenextreme verwenden die **Loadergruppe**. Gruppe 1 entspricht der nullbasierten Laufzeit-/Debug-Section 0; Gruppe 0 ist gebietsweit. Die offenen Phase-0-Übergangspunkte verwenden dagegen die dort gespeicherten Sectionnummern. Insbesondere **AREA13/Section1 ist Loadergruppe2**; ihr offener Ending-Zustand wurde nicht durch einen Test von AREA13/Gruppe1 erledigt.

## Referenzbuild

| Prüfung | Ergebnis | Art |
|---|---|---|
| Primärer Stand | `354570dd193441a81a77d1f9b83fe32743942b02`, unveränderte Spielquellen | gemessen |
| Case-sensitive Checkout | APFS Case-sensitive, `/Volumes/TombiPhase0B/Tombi-Decomp`; Rand.c und rand.c getrennt | gemessen |
| Originale gegen Rev.-0-Profile | 26/26 passend, MAIN0 SHA-1 `118459cef9b3747f57b13a498c475ffb8ab512ec` | gemessen/berechnet |
| Eigenständige Links gegen Originale | 26/26 byteidentisch, einschließlich MAIN und sämtlichen Profil-Overlays | gemessen |
| Gelinkte Source-Einheiten | 3.642/3.673 als C; 31 ASM-Fallbacks; 0 C-Kompilierfehler | gemessen, kein Funktions-/Byte-Matchingprozentsatz |
| Nativer Port | CMake-Generierung/Konfiguration erfolgreich; ARM64-Compile scheitert an `-m32 -march=i686` | gemessen/blockiert |
| wasm32→wasm2c-Alternative | fehlender WASI-Sysroot/LLVM-Werkzeuge; tatsächliche Headerfehler, weitere Linux-/ELF-Annahmen | gemessen/blockiert |
| Ausführbare Alternative | Original-MIPS im isolierten Python-HLE, Profil rev0, originale Disc/Ladelisten | gemessen, kein nativer Portlauf |

Der Wrapper verwendet auf macOS `multiprocessing=fork`, die isolierte maspsx-Kopie einen dokumentierten Python-3.9-Kompatibilitätsfix; die Matching-Spielquellen bleiben unverändert. Toolchain-/Paketidentitäten, konkrete Fehlermeldungen, C-Anteile und jeder einzelne Original-/Linkhash: [Referenzprüfung](runtime/reference_build.json), [Umgebung](runtime/reference_environment.json), [Build- und Laufzeitanleitung](runtime/RUNTIME_REPORT.md). Bytegleiches Linken mit ASM-Fallback ist nicht identisch mit vollständig gematchtem C oder einer nativen ARM64-Ausführung.

## Laufzeitinstrumentierung und Stichprobe

Die normale Controllerfolge umfasst **1.068 Tabellen**, davon 921 mit bestätigtem Gameplay-Flag, ausschließlich AREA00/Gruppe1. Zwölf künstliche Debugfenster erreichen die tatsächlich geladenen Zielzustände; sie belegen keine normalen Übergänge oder Eventerreichbarkeit. Bootstrap, Menü, Lader und Gameplay werden getrennt aggregiert. [Messwerte](runtime/measurements.json) enthalten Minimum, Median, Maximum sowie P90/P95/P99 mit linearer Interpolation bei q×(N−1), je Traceklasse/Szenario/geladenem Gebiet/Zustand.

**Gemessen im HLE; Statistiken berechnet, pro DrawOTag-Tabelle mit Gameplay-Flag:**

| Loadergruppe | N | GP0-Polygone min / Median / P95 / max | GTE-transformierte Vertices max | unterschiedliche eingereichte WMD-Zeiger max | Renderlistenbytes max |
|---|---:|---|---:|---:|---:|
| AREA06/1 (künstlich) | 180 | 0 / 338 / 366 / 379 | 4059 | 12 | 16680 |
| AREA09/1 (künstlich) | 163 | 0 / 316 / 317 / 321 | 3228 | 13 | 15552 |
| AREA03/5 (künstlich) | 164 | 0 / 229 / 237 / 238 | 2557 | 10 | 11868 |
| AREA09/2 (künstlich) | 164 | 0 / 14.5 / 15 / 15 | 46 | 1 | 1068 |
| AREA05/1 (künstlich) | 176 | 0 / 22 / 64 / 64 | 311 | 0 | 5908 |
| AREA05/3 (künstlich) | 176 | 0 / 22 / 64 / 64 | 311 | 0 | 5908 |
| AREA00/1 (künstlich) | 176 | 0 / 418 / 418 / 419 | 2102 | 16 | 20412 |
| AREA00/2 (künstlich) | 131 | 0 / 480 / 480 / 481 | 4173 | 29 | 22512 |
| AREA00/3 (künstlich) | 163 | 0 / 128 / 128 / 128 | 3565 | 22 | 6904 |
| AREA00/1 (normale Eingaben) | 921 | 0 / 419 / 430 / 431 | 2102 | 16 | 21640 |

Minimum 0 schließt Leer-/Fade-Tabellen ein; es wird nicht nachträglich als fehlender Wert entfernt. Auch AREA13/Gruppe1, AREA02/2 und AREA04/15 wurden beobachtet. [coverage_master.json](runtime/coverage_master.json) weist **alle 134 Gruppen** einzeln aus: zwölf mit HLE-Beobachtung, 122 ausdrücklich nicht untersucht. Nur eine Gruppe enthält normale Spielstart-Eingaben. Keine zeitgewichteten Gesamtspiel-Perzentile oder vollständigen Worst-Case-Obergrenzen ableiten.

Der historische Raw-Key `event=frame` und der HLE-Zähler `frame` zählen DrawOTag-Aufrufe, keine nachgewiesenen Videobilder oder Logikschritte. DrawPrim ist nicht enthalten. Eingereichte Polygone sind **keine nach Verdeckung tatsächlich sichtbaren Polygone**. Der untersuchte Software-Rasterizer kann Pixelherkunft nicht ohne einen separaten vollständigen Provenancepass liefern: spätere Polygone/Sprites/Tiles, Semitransparenz, Clear/MoveImage und Bufferwechsel müssen einbezogen werden. Die rasterlos erfassten Traces enthalten nicht die vollständige dafür nötige GP0-/VRAM-Historie. Eine nachträgliche Last-Table-Rasterung würde keinen verlässlichen Sichtbarkeitswert ergeben.

| Anforderung | Tatsächlich erfasste Evidenz | verbleibende Grenze |
|---|---|---|
| Laden / Gebietswechsel | CdRead-LBA/Sektoren/Ziel, benannte Loader-/Loadlistenaufrufe, geladene IDs | HLE synchron; keine echten CD-Latenzen oder vollständige Übergangsclosure |
| Allokation / Freigabe | benannte feste Objektpoolaufrufe, Rückgaben/Fehlschläge | kein vollständiger Heap-/Stack-Peak; Bytegrößen und permanente/temporäre Lebenszeiten unbekannt |
| Modelle | Draw-Aufrufe und verschiedene WMD-Zeiger je Tabelle | keine vollständige lebende Objekt-/Instanzmenge |
| Polygone / Vertices | eingereichte GP0-Polygone, tatsächlich ausgeführte RTPS/RTPT-Transformationen | endgültiger Pixelbeitrag unbekannt; mehrfach transformierte Vertices zählen mehrfach |
| Texturen / Paletten / Sprites | GP0-Page-/CLUT-Wechsel, Uploadrechtecke, Sprite-/Tilekommandos | tatsächliche abgetastete/residente Zieltexturmenge unbekannt |
| Renderlisten | Paketanzahl und vollständige Paketbytes einschließlich Verkettungswörtern | PS1-Format; kein Zielrenderer- oder GPU-Zeitbudget |
| Kamera | CAMERA_SCROLL-Wörter; 2.949 bestätigte Gameplay-Samples in 13 getrennten Folgen | Scrollsteuerwerte sind ohne vollständige Matrix/Achseninterpretation keine Weltkamera-Frusta |
| Animation / Audio / Events | Animationspfade, einige Sound-/Ressourcenargumente | Audiostubs, abgefangene Pfade und unbekannte dauerhafte Bindungen verhindern vollständige Liveness |

**Gemessen:** 257 CD-Read-, 2.073 Upload- und 122 benannte Lader-/Ressourcenaufrufe; 1.314 erfolgreiche beobachtete Objektpoolrückgaben. Diese Zähler sind weder Bytes im Heap noch gleichzeitig aktive Ressourcen. Sound ist gestubbt, Filme werden übersprungen und VBlank instruktionsgetrieben injiziert; **keine FPS-, Audio-Unterlauf- oder reale Simulationsratenmessung**.

Quellenbasiert wartet `gameMainTask` einen fertiggestellten Hauptschleifendurchlauf; dessen Abschluss wartet auf mindestens einen PAL-VBlank. **Nominell 50 Schritte/s**, wenn die Arbeit rechtzeitig fertig wird; kein fester Catch-up bei langsamen Originalframes nachgewiesen. Die Zielsimulation muss Schrittfolge und Timersemantik erhalten, bevor sie von 25-FPS-Rendering getrennt wird.

## Experimenteller Offline-Konverter

Alle 227 WMD-Laderecords (109 byteverschiedene Modelle) wurden in drei Layouts geschrieben und dekodiert. Jeder vollständige Quellbyte-Roundtrip stimmt überein, einschließlich Objekt-/Batch-/Eckreihenfolge, signed Koordinaten, UV-Nähten, Farb-/Kommandowörtern, Normalen und unbekanntem Padding. Textur-/Materialreferenzen sind Wörterbuchindizes. Das packed-Layout speichert exakte Q0-Differenzen mit achsenweisen Bitbreiten; es quantisiert nicht. WHM, APD, WSS, FOUR, Audio und Animation bleiben unverändert. Statische Beleuchtung wurde nicht eingebrannt. [Format und Grenzen](../docs/GEOMETRY_FORMAT.md).

| Layout | Bytes über sämtliche WMD-Laderecords | Nachweisart |
|---|---:|---|
| Original | 8424760 | gemessen/summiert |
| corner_indexed | 7742248 | tatsächlich serialisierte Bytes, summiert |
| indexed | 6539896 | tatsächlich serialisierte Bytes, summiert |
| packed | 6173439 | tatsächlich serialisierte Bytes, summiert |

Die Summen zählen mehrfach referenzierte Banken mehrfach und sind keine RAM-Peaks. Vollständige Attributdeduplizierung kann mehr Speicher kosten als reine Positionsindizes; AREA06/1 wächst im corner_indexed-Layout auf 344.924 B. Das sichere Materialmodell bewahrt ganze Präfixe/Trailer und ist ein erster Optimierungskandidat, kein bereits optimaler Codec.

| Priorisierte Loadergruppe | ursprüngliche Polygone aller WMD der Gruppe | Quell-WMD-Bytes | packed derselben Gruppe | max. Standard-Arbeitsset inkl. Cacheverwaltung |
|---|---:|---:|---:|---:|
| AREA06/1 | 6910 | 327132 B | 285194 B | 342446 B |
| AREA09/1 | 5521 | 297972 B | 239418 B | 256470 B |
| AREA03/5 | 5329 | 254264 B | 181465 B | 203701 B |
| AREA09/2 | 13 | 660 B | 610 B | 4085 B |
| AREA05/1 | 0 | 0 B | 0 B | 616 B |
| AREA05/3 | 0 | 0 B | 0 B | 616 B |
| AREA00/1 | 4947 | 260768 B | 216699 B | 239629 B |
| AREA00/2 | 4947 | 260768 B | 216699 B | 239629 B |
| AREA00/3 | 4947 | 260768 B | 216699 B | 239629 B |

Die ersten drei Zahlenspalten betreffen nur die Abschnittsgruppe. Das gleichzeitige Zell-Arbeitsset enthält zusätzlich Basisbanken, Prefetch und Verwaltung. AREA09/1 enthält 5.521 gespeicherte Polygone insgesamt, davon 4.124 statische Raumkandidaten; AREA03/5 entsprechend 5.329 insgesamt und 5.062 statisch. Die unterschiedlichen Populationen werden nicht gleichgesetzt.

**Berechnet aus den vorhandenen Phase-0-Messungen:** AREA05/1 und /3 enthalten jeweils 1.218.500 B containerexpandierte Quellen beziehungsweise 743.364 B Nicht-GRPX-Slices. Ihre kleine WMD-Geometriemenge beseitigt dieses eigenständige Ressourcenrisiko nicht; der Abschnitt passt deshalb nicht schon als Ganzes in 512 KiB Program RAM. Dateien, Slices und Uploads sind überlappende Sichten und werden nicht addiert. [Unveränderte Phase-0-Grundlage](resource_pressure.json).

## Sichtzellen, Chunking und Ressourcenmodell

kind 0x50 ist ein statischer Kandidat; dynamische/ungeklärte Banken werden vollständig gehalten und nicht aus ihren lokalen Koordinaten ausgeblendet. Byteidentische gespeicherte Banken zählen einmal, Mehrfachinstanzen bleiben unbekannt. Statische Polygone gehören einem Schwerpunktchunk; dessen vollständige AABB bestimmt die Auswahl, damit grenzüberspannende Polygone erhalten bleiben. Zwei Nachbarzellen werden vorausgeladen, gemeinsame Chunks nicht doppelt gezählt. Nicht referenzierte Chunks werden vor neuen Allokationen freigegeben; am Gruppenwechsel werden alte Daten vollständig entfernt. Am Modellende verbleiben 0 B.

Die vier Schritt/Fenster-Paare 256/512, 512/1024, 1024/2048 und 2048/4096 verwenden ursprüngliche Koordinateneinheiten. Es handelt sich um **simulierte orthographische x-Slab-Hüllen mit allen y-/z-Tiefen**, ohne Verdeckungsannahme. Innerhalb der beschriebenen Hülle fehlen bei der konservativen AABB-Prüfung null Kandidaten. Das ist keine Garantie für unbekannte Originalfrusta, Drehungen oder Eventdeformationen. Auch die engste Hülle benötigt AREA06/1 maximal 220.501 B vor zusätzlicher Cacheverwaltung. [Vier Experimente und Verteilungen](geometry/GEOMETRY_REPORT.md).

| Geometriebudget | alle Standardzellen der Gruppe im Slot | zusätzlich geschätzter 16-KiB-Workspace passend | max. kompletter Geometriebedarf |
|---:|---:|---:|---:|
| 32768 B | 87 / 134 | 84 / 134 | 342446 B |
| 40960 B | 90 / 134 | 84 / 134 | 342446 B |
| 49152 B | 90 / 134 | 84 / 134 | 342446 B |
| 65536 B | 96 / 134 | 84 / 134 | 342446 B |

Gezählt werden sämtliche aktiven und prefetched serialisierten Chunks, vollständige gespeicherte dynamische Banken, 64-B-G0B-Header, Quellindexmaps, Zellheader/PVS, Chunkverzeichnis und Cacheverwaltung. Zusätzlich bleiben Code, Stacks, Heap, Simulationskopie, Texturen, Animation, Transform-/Sortierarrays, SDRAM-Transfer und Dekompression in den getrennten Poolbudgets reserviert. Der geschätzte Workspace 12 B/Vertex + 8 B/Sortierpolygon erreicht AREA06/1 115.428 B gegenüber 16.384 B geplant. Slot-Fit allein gilt ausdrücklich nicht als vollständiger Architektur-Fit.

Im Hybrid-Stressprofil passen 32/40-KiB-Geometrieslots in die vollständigen Reservationen. 48/64 KiB überschreiten SDRAM bei unveränderten übrigen Kategorien um 8/24 KiB. CD-only überschreitet SDRAM bei 32/40/48/64 KiB um 16/24/32/48 KiB und Program RAM zusätzlich um 48 KiB. Dies sind **geschätzte Codeannahmen, berechnete Summen**, kein Unmöglichkeitsbeweis für andere Linker-/Overlayentwürfe.

ROM bleibt auf höchstens 4.194.304 B begrenzt; tatsächliche Linker-/Assetgrößen sind offen. Im Program RAM werden die bisherigen 96 KiB kalten Daten in ein 64-KiB-Geometriefenster und 32 KiB sonstige kalte Daten unterteilt. Word RAM hält zwei getrennte 128-KiB-Banken. Fragmente bis 32 KiB auf der Program-/Word-Seite werden über höchstens 8-KiB-SDRAM-Teilkopien transportiert; vorhandene 12 KiB Transfer und 8 KiB Decode im SDRAM zählen separat. Kein Program-/Word-RAM-Bereich wird als direkt adressierbare SH2-SDRAM-Erweiterung angenommen.

Originalressourcen benötigen teils mehr als 64 KiB monolithischen Decode-Platz; sie müssen unabhängig neu gepackt werden. Geschätzte I/O-Szenarien verwenden 100 KiB/s effektiv beziehungsweise die theoretische 1x-Mode-1-Obergrenze 150 KiB/s, 24 KiB/s PCM-Konkurrenz, 500/150 ms Seek sowie 500 ms CDDA-Wiederanlauf. Das ist keine Laufwerksmessung. CDDA wird bei Datenzugriffen unterbrochen; echte Vorladefristen sind ohne validierte Kamerazeiten unbekannt. [Streamingmodell und sämtliche getrennten Pools](../docs/RESOURCE_STREAMING.md).

## Texturen und alternative Ausgabeprofile

**Berechnet:** Basis + AREA09/2 schreiben kumuliert 688.128 B GRPX, berühren als exakte Rechteckunion jedoch 647.168 B PS1-VRAM; 40.960 B sind wiederholte Writes. Tatsächlich abgetastete Texel, SYSTEM-/dynamische Sprite-Writes, Paletten-Liveness und die konvertierte 32X-Texturbelegung bleiben unbekannt. Der Uploadfußabdruck wird nicht als gleichzeitig benötigter Zielatlas ausgegeben.

| Ausgabeprofil | je 128-KiB-Framebufferbank inkl. Zeilentabelle | Bewertung |
|---|---:|---|
| 320×224×8 Bit | 72.192 B | berechnet passend; bevorzugte Ausgangskonfiguration |
| 256×224×8 Bit | 57.856 B | berechnet passend; 14.336 B weniger je Bank, 20 % weniger Pixel |
| 320×224×16 Bit | 143.872 B | berechnet 12.800 B Überlauf je Bank |

Geringere Pixelzahl schafft keinen zusätzlichen SDRAM-Pool und belegt keine Bildrate. PAL-Ausgabe bleibt 50 Hz; Renderziel 25 FPS entspricht berechnet 40 ms, Mindestziel 20 FPS 50 ms mit 2/3-VBlank-Spacing. Die Originalsimulation wird nach ihrer Warte-/Timersemantik behandelt. Kein CPU-Eigentümer ist entschieden. [Aktualisierte Speicherbewertung](../docs/MEMORY_BUDGET.md).

## Offline-Visualisierung

Elf ausgewählte Ladegruppen besitzen Original-/Konvertiert-Drahtgitterbilder (1.280×620), statische Zellansicht und interaktiven Offline-HTML-Viewer: alle neun priorisierten Gruppen plus klein AREA04/6 (171 Raumkandidaten) und median-naher positiver Raum AREA14/8 (980). Diese Repräsentanten stammen aus der Verteilung statischer Raumbytes; die Laufzeit-Zusatzstichprobe AREA02/2 und AREA04/15 ist eine andere Population. **Null vollständige Polygonrecord-Abweichungen**; der Vergleich prüft Attribute und Reihenfolge zusätzlich zum Bild.

[Lokaler Geometrieviewer](/Volumes/Privat/Projects/tombi-phase0b-private/viewer-v2/index.html) · [Bildmanifest und Hashes](geometry/viewer.json) · [Viewerbericht](geometry/VIEWER_REPORT.md). AREA05/1, AREA05/3 und AREA09/2 sind ausdrücklich leere statische WMD-Ansichten; ihre Sprite-/Hintergrundgrafik ist nicht damit validiert. Auch andere Gruppen enthalten keine räumlich platzierten dynamischen Akteure. Texturen, Beleuchtung und PS1-Rastergleichheit sind nicht implementiert.

13 weitere getrennte Scrollfolgen enthalten 2.949 beobachtete Gameplay-Samples (921 normale Eingaben, 2.028 Debug-Auswahl). Der Scrollplot interpretiert die signed16.16-Steuerwerte, projiziert sie aber **nicht ungeprüft als Weltkamera auf WMD-Geometrie**. Achsentausch, Offsets und separate Viewmatrix verhindern derzeit die sichere Welt-/Frustumzuordnung. Kein Clamping und kein falscher Nullfehler bei außerhalb liegenden Zellen: `outside_cells_count=null`. [Scrollbericht](runtime/CAMERA_VIEWER_REPORT.md), [Quelle und Grenzen](../docs/RUNTIME_CAMERA_VIEWER.md).

## Offene Phase-0-Punkte

| Punkt | Neue Evidenz | verbleibend |
|---|---|---|
| AREA13/Section1 = Gruppe2 | eigene Ending-/Kamerabehandlung im Quellcode, zweites gewöhnliches Tabellenfeld kein gültiger RAM-Zeiger; Ressourcen bekannt | Endingpfad, reale Bindungen und Erreichbarkeit nicht untersucht; Gruppe1-Test deckt dies nicht ab |
| AREA15 | 9 WSS-Skripte + 9 CLUT-Container, kein eigenständiger Loader/X015 | genaue Eventphasen, Dauerbindungen und gleichzeitiger Bestand unbekannt |
| AREA18/Section0 → AREA01/Section5 | gespeicherter Kandidat; AREA18/Gruppe1 leer, gewöhnlicher Handler behandelt Section1/2 | ungenutzt/legacy möglich; kein Erreichbarkeitsbeweis und kein vollständiger Ausschluss anderer Skriptpfade |
| dynamische Modelle/Animation/Events | benannte HLE-Pool-/Loader-/Animationsaufrufe, gespeicherte Banken und Drawzeiger | volle Referenz-/Freigabeclosure, Mehrfachinstanzen und permanente Bytes unbekannt |
| tatsächliche Texturbelegung | exakte GRPX-Rechteckunion und beobachtete dynamische Uploads | finale Texel-/Paletten-Liveness sowie Zielkonvertierung unbekannt |

[Quellengebundene Detailprüfung](streaming/open_issues.json). Alle 122 nicht beobachteten Loadergruppen und nicht ausgeführten Event-/Türzustände bleiben ausdrücklich offen.

## Reproduktion und Validierung

Die vorhandene Extraktion `generated/disc` und Phase-0-Metadaten werden wiederverwendet; kein erneuter Disc-Scan ist für diese Schritte erforderlich. Konvertierte Ressourcen, PVS, Viewer-Payloads und Bilder bleiben physisch außerhalb dieses Git-Repositories. Raw-Traces, Zustände, Referenzquellen und Linkprodukte liegen in ignorierten lokalen Pfaden.

```sh
make test
python3 tools/reference_build.py audit
python3 tools/phase0b_runtime.py coverage
python3 tools/phase0b_geometry.py --private-out /externer/frischer/pfad/geometry
python3 tools/phase0b_streaming.py
python3 tools/geometry_viewer.py --root /externer/frischer/pfad/geometry --output /externer/frischer/pfad/viewer --report reports/geometry/viewer.json
python3 tools/verify_phase0b.py --geometry-private /Volumes/Privat/Projects/tombi-phase0b-private/geometry-v2
python3 tools/check_repository.py --out reports/PHASE_0B_REPOSITORY_SAFETY.json
```

Für einen neuen Geometrielauf im Verifikationsbefehl dessen tatsächlichen privaten Pfad verwenden. Isolierter Build, HLE-Capture und Scrolladapter: [Runtimeanleitung](runtime/RUNTIME_REPORT.md), [Kameraadapter](../docs/RUNTIME_CAMERA_VIEWER.md). `make phase0b-static PHASE0B_PRIVATE=/externer/frischer/pfad` bündelt den statischen Konverter-/Streaming-/Viewerlauf; der Referenzbuild wird nicht unnötig wiederholt.

[PHASE_0B_VERIFICATION.json](PHASE_0B_VERIFICATION.json) prüft 227 Records/327 einzigartige Layoutdateien, Quellbyte-Rückwandlung, sämtliche 402 privaten Konverterartefakte, 134 Gruppen/329 Zellen, Viewerhashes, erneut berechnete HLE-Statistiken und die 26 Original-/Linkdateien. Unit-Test- und Repositoryprüfung stehen separat in [PHASE_0B_VALIDATION.md](PHASE_0B_VALIDATION.md). Negative Budgetbefunde sind erwartete Ergebnisse, keine unterschlagenen Testfehler.

## Abschlusskriterien und Folgeentscheidung

| Kriterium | tatsächlicher Stand |
|---|---|
| Referenzbuild untersucht | erfüllt: case-sensitive, 26 unabhängige Bytevergleiche; native ARM64-Ausführung blockiert, HLE-Alternative lauffähig |
| reale Laufzeitanforderungen soweit möglich | teilweise: Original-MIPS-HLE-Stichprobe, normale Eingaben getrennt; vollständige reale Peaks/Pixelvisibilität/Timing offen |
| Geometriekonverter implementiert/getestet | erfüllt für WMD-Rendergeometrie, drei verlustfreie Layouts; andere Ressourcen unverändert |
| Original/konvertiert verglichen | erfüllt für Bytes und 11 statische Drahtgitteransichten; vollständige Grafik-/Animationsgleichheit offen |
| Worst Cases gesondert geprüft | erfüllt als statischer Bestand und begrenzte künstliche Laufzeitfenster; nicht vollständige Eventzustände |
| Sichtzellen/Speicher überprüft | erfüllt für vier synthetische Hüllen und vollständige geschätzte Poolreservationen; große Szenen passen nicht, echte Kameragarantie offen |
| konkrete Hardwaretests vorgeschlagen | erfüllt, mit Eingaben/Varianten/Messgrößen/Entscheidungsschranken in der Roadmap |
| keine Originalspieldaten in Git | Repositoryprüfung separat; Konverter-/Bildartefakte extern, kein Staging/Commit/Upload |

**Begründete Folgeentscheidung:** Phase 1 nur als begrenzten technischen Messversuch empfehlen. Die Referenzsemantik ist belastbarer und die Größenrisiken sind jetzt konkret reproduzierbar. Die geringe eingereichte Polygonstichprobe gegenüber dem gespeicherten Bestand spricht für weitere kameragebundene Auswahlforschung; sie beweist noch keine passende Speicher- oder Framezeitgrenze. Vollportierung und endgültige CPU-Aufteilung bleiben bis zu kamerakalibrierter PVS, Zieltexturen, tatsächlichen Lebenszeiten, Linkermaps sowie Transfer-/Render-/Audio-Hardwaredaten zurückgestellt.
