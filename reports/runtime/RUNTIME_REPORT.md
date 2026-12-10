# Phase 0B – Referenzbuild und Laufzeitbeobachtung

Stand 10.12.2026. **Gemessen** bezeichnet Datei-/Toolprüfungen oder tatsächlich ausgeführte Original-MIPS-Instruktionen im unten beschriebenen HLE. Das ist keine Messung auf PlayStation, 32X oder Mega-CD. **Berechnet** sind Statistiken und Quellcodeableitungen. **Unbekannt** bleiben alle ausdrücklich offenen Größen.

## Referenzbuild

Der unveränderte Commit `354570dd193441a81a77d1f9b83fe32743942b02` liegt sauber auf einem **case-sensitiven APFS-Volume** unter `/Volumes/TombiPhase0B/Tombi-Decomp`. `Rand.c` und `rand.c` sind getrennte, unterschiedliche Dateien. Die Sparsebundle-Datei liegt unter dem ignorierten `reference/`; Disc und generierte Linkprodukte werden nicht versioniert.

**Gemessen: 26 von 26 Rev.-0-Profilen passen zur lokalen Disc; alle 26 unabhängig gelinkten Programme sind byteidentisch mit ihren Originaldateien.** MAIN0, X000, sämtliche im Profil vorhandenen Gebiets- und acht Systemoverlays wurden einzeln verglichen. Einzelhashes, Dateigrößen und C-Anteile: [reference_build.json](reference_build.json). Gemeinsame Varianten erklären fehlende eigenständige X007/X012; AREA15 besitzt kein eigenes Gebiets-X-Overlay.

**Gemessen:** 3.642 von 3.673 ausgewählten Source-Einheiten wurden als C in den Link übernommen. 31 bleiben ASM-Fallbacks wegen nicht passender Daten/Layouts bzw. nicht passend erzeugter Bytes; es gab **null C-Kompilierfehler**. Source-Einheiten sind weder Funktions- noch Byte-Matching-Prozente. Die Upstream-Angabe 99,60 % wird dadurch ausdrücklich nicht als eigene Messung wiederholt. Byteidentität alleine kann auch mit ASM-Fallback erreicht werden; dieser Unterschied wird separat ausgewiesen.

Die Matching-Toolchain ist auf ARM64 ausführbar: old-gcc Release 0.17 (`gcc-2.7.2-psx-macos`, `gcc-2.8.1-psx-macos`), maspsx Commit `2ef6e9cdd32a08d63955bd1982cb07d2c9e912fc`, GNU MIPS Binutils 2.47. Unter macOS setzt der Wrapper `multiprocessing` auf `fork`, da Upstream bei `spawn` den modulspezifischen Rev.-0-Ausgabepfad verliert. Nur im lokalen maspsx-Tool wurde `from __future__ import annotations` für Python 3.9 vorangestellt. Matching-Spielquellen bleiben unverändert. PSY-Q-Header stammen aus dem schon vorhandenen, fixierten zweiten Referenzcheckout und bleiben außerhalb Git. Tool-/Archivhashes und installierte Pakete: [reference_environment.json](reference_environment.json).

**Native Ausführung blockiert:** CMake erzeugt 3.155 Port-C-Quellen, löst 595 Adressliterale ohne unaufgelöste Literale auf und konfiguriert erfolgreich. Der tatsächliche Compile scheitert unter AppleClang: `-arch arm64 -m32 -march=i686` → `unsupported argument 'i686'`. Der klassische Port setzt 32-Bit-Zeiger voraus. Der alternativ versuchte wasm32→wasm2c-Weg erzeugt ebenfalls seine Portquellen, scheitert anschließend mit 56 Compilefehlern, insbesondere fehlendem `wasi/api.h` und `stdio.h`. Er benötigt WASI-Sysroot/LLVM-Werkzeuge; zusätzlich zeigen Hostquellen Linux-/ELF-Annahmen (`.type`, Symbolnamen, `stat.st_atim/st_mtim`). Das bloße Entfernen von `-m32` wäre keine korrekte ARM64-Portierung. Tatsächliche Fehlerprotokolle liegen neben dem Bericht. Kein nativer Portlauf wird behauptet.

## Ausgeführte Laufzeitreferenz

Als isolierte Alternative läuft `tools/psxemu` desselben Commits, **Profil `rev0`**, auf dem Original-MAIN0 und der Originaldisc. Das ist ein blockkompilierender Python-R3000A-Interpreter mit GTE und HLE-Bibliotheken. Der originale Loader, Ressourcenlisten, MIPS-Spielcode, Animation und die Erstellung der Ordering Tables laufen tatsächlich. Die Analyse ersetzt keine unbekannten Funktionen mit erfundenen Nutzlasten.

Eine normale Sequenz startet am Titel, drückt Start und ausschließlich Controllerknöpfe; sie schreibt keine Debug-/Spielzustandsadressen. Sie ist als `normal_new_game_input` klassifiziert. Anschließend werden getrennte, ausdrücklich **künstliche** Zustände über das originale Debugmenü geladen (`artificial_debug_select`). Diese bestätigen weder reguläre Erreichbarkeit noch Eventvollständigkeit. Bootstrap und Ladezustände sind weitere getrennte Gruppen. `gameplay_running` setzt den beobachteten Taskmodus/Schritt sowie das Load-Flag voraus. Geladene IDs stammen aus `LOADED_AREA/SECTION`; die gewählten Debug-IDs werden separat protokolliert.

**Die Bezeichnung AREA06/1 meint Loadgruppe 1 und damit Debug-Section 0.** Allgemein: Gruppe = Section + 1; Gruppe 0 ist gebietsweit. Diese Zuordnung verhindert Tests der falschen Räume.

Erfasste Operationen:

- `CdRead` und `LoadImage`: LBA, Sektorzahl, Ziel/Uploadrechteck und Bytevolumen;
- MAIN-gebundene Lader-/Loadlistenaufrufe und Soundset-Auswahl;
- benannte Objektpool-Allokationen und Freigaben, Rückgaben/Fehlschläge;
- drei Modell-Drawpfade, Anzahl Aufrufe und unterschiedlicher WMD-Zeiger pro Tabelle;
- tatsächlich ausgeführte GTE-RTPS/RTPT-Operationen mit 1 bzw. 3 transformierten Vertices;
- DrawOTag-Pakete, deren vollständige Bytezahl, GP0-Polygon-/Sprite-/Tilekommandos, Texturseiten- und CLUT-Wechsel;
- Animationsaufrufe, einige Audio-Kommandopfade und gebundene Ressourcenargumente;
- tatsächliche geladene Gebiets-/Sectionwechsel und `CAMERA_SCROLL`-Wörter pro Tabelle. Deren Positionsfelder liegen bei Byteoffset +8/+12/+16 (signed 16.16), siehe Upstream `include/tomba/camera.h`. Das ist ein projektiver Scrollanker mit möglichem Achsentausch, **keine rekonstruierte Weltkamera**; VIEW_CAMERA-Matrix und zugehöriger Achsenmodus wurden nicht erfasst. Eine Weltüberlagerung dieses Pfads wäre unbegründet.

### Grenzen der Messungen

**Eingereichte Polygone sind keine nach Verdeckung tatsächlich sichtbaren Polygone.** Offscreen-, transparente oder überdeckte Primitive können darin enthalten sein. Der finale Pixelbeitrag bleibt `null`. Die Rasterung ist im Messlauf abgeschaltet; Geometrievergleich und Viewer sind unabhängig davon. Pro DrawOTag wird eine Renderliste gezählt, nicht automatisch ein physisch ausgegebenes Videobild. Renderlistenbytes zählen jedes Paket einschließlich seiner Link-/Längenwörter.

**Geprüfte Raster-Instrumentierbarkeit:** Upstream `tools/psxemu/gpu.py` stellt `_plot` als gemeinsamen Pixel-Schreibpfad bereit; `_tri` und `_rect` filtern zuvor transparente Texel. Ein Zähler „Polygon hat irgendwann Pixel geschrieben“ wäre dennoch keine finale Sichtbarkeit: spätere Polygone, Sprites, Tiles und Linien können es vollständig verdecken. Eine korrekte HLE-Metrik benötigt pro Pixel Herkunft/Beitrag über alle GP0-Kommandos, `DrawPrim`, Clear/Fill, VRAM-Kopien und Framebufferwechsel hinweg. Die vier Semi-Transparenzmodi und das texelweise `trans_bits` erfordern erhaltene Hintergrundbeiträge beziehungsweise Ersetzen bei opaken Texeln. Selbst dieser Pass wäre nur HLE-Sichtbarkeit: Upstream nennt fehlenden Maskbit-Test, Dithering/Interlace und eine approximierte Dreiecksfüllregel.

Die vorliegenden messenden `render=False`-Traces enthalten keine GP0-Nutzlasten und keine vollständig gerenderte Textur-/DrawPrim-/VRAM-Historie. Eine nachträgliche Rasterung allein der letzten Tabelle würde diese Voraussetzungen verletzen. Deshalb wurde kein scheinpräziser Pixelzähler ergänzt. Ein separater, vollständig rasternder Provenienzpass mit Tests für opake Überdeckung, Nulltexel, jeden Blendmodus, Sprites und VRAM-Kopien ist ein konkreter nächster Referenztest; finale Pixelvisibilität bleibt in diesem Bericht ehrlich `null`.

Unterschiedliche eingereichte WMD-Zeiger sind eine messbare aktive Drawmenge, keine vollständige Census aller lebenden Modelle oder Objektinstanzen. Das Spiel benutzt vorallokierte feste Objektpools; Objekt-Allokation ist kein allgemeines `malloc`. Ressourcen werden außerdem über Ladeplätze, feste Adressen und Tabellen gebunden. Aus Allokationsaufrufen folgt kein vollständiger Heap-Peak. Permanente/temporäre Ressourcenbytes und vollständige Freigaben bleiben unbekannt.

Audio/Soundhardware ist im HLE gestubbt, Filme werden übersprungen; CD-Lesevorgänge sind synchron und das Timing ist künstlich. Einige Soundfunktionen werden durch HLE vor der CPU-Tracefunktion abgefangen; ihre vollständigen Aufrufzahlen sind nicht erfasst. VBlank wird nach Instruktionspaketen injiziert. **Keine gemessenen FPS, CD-Latenzen, SPU-/PCM-Peaks oder Audio-Unterläufe ableiten.** VRAM-Uploadvolumen bleibt ein Volumen einschließlich Überschreibungen; gleichzeitig belegte Textur-/Palettenbytes werden nicht daraus abgeleitet und bleiben `null`.

### Messdateien und Abdeckung

[measurements.json](measurements.json) trennt jede Traceklasse, jeden Testfall, geladene IDs und Lade-/Gameplayzustände. Enthalten sind N, Minimum, Median, Maximum, P90/P95/P99 mit linearer Interpolation bei `q*(N-1)` **pro Ordering Table**. Kurze Fenster, ungleich verteilte Aufenthalte und einzelne Anfangszustände erlauben keinen zeitgewichteten Gesamtspiel-Perzentilwert. Die `coverage`-Liste dokumentiert das tatsächlich erreichte Ende, Fensterlänge, Fehler und nicht bestätigte Testfälle. Ein Instruktionslimit kann ein Fenster vor der gewünschten Tabellenzahl beenden.

Raw-Trace, Speicherzustände und Bilder bleiben unter `generated/phase0b/runtime/` außerhalb Git. Der Bericht hält nur statistische Metadaten und den Tracehash fest. Alle nicht ausgewählten Abschnitte und Eventzustände sind **nicht untersucht**; insbesondere door-/inheritanceabhängige Räume, AREA15-Ereignisskripte, AREA18/0→AREA01/5, vollständige Animation-/Ereignisclosure und echte Audiolebenszeiten bleiben offen. AREA13/Gruppe1 wird gesondert versucht; der Status steht in `coverage`.

### Tatsächliche Stichprobenwerte

**Gemessen im HLE, pro DrawOTag-Tabelle mit `gameplay_running=true`; Ladefenster und andere Zustände sind separat in JSON erhalten.** Minimum 0 kann Fade-/Leertabellen einschließen. Alle Werte sind Stichproben, keine Obergrenzen des Spiels.

| Testfall | Klasse | N | Polygone min / Median / P95 / max | GTE-Vertices max | verschiedene WMD-Zeiger max | Listenbytes max |
|---|---|---:|---|---:|---:|---:|
| AREA00/group1 | künstliches Debugmenü | 176 | 0 / 418.0 / 418.0 / 419 | 2102 | 16 | 20412 |
| AREA00/group2 | künstliches Debugmenü | 131 | 0 / 480.0 / 480.0 / 481 | 4173 | 29 | 22512 |
| AREA00/group3 | künstliches Debugmenü | 163 | 0 / 128.0 / 128.0 / 128 | 3565 | 22 | 6904 |
| AREA02/group2 | künstliches Debugmenü | 159 | 0 / 12.0 / 12.0 / 12 | 10 | 0 | 744 |
| AREA03/group5 | künstliches Debugmenü | 164 | 0 / 229.0 / 237.0 / 238 | 2557 | 10 | 11868 |
| AREA04/group15 | künstliches Debugmenü | 188 | 0 / 176.0 / 181.0 / 188 | 787 | 1 | 8832 |
| AREA05/group1 | künstliches Debugmenü | 176 | 0 / 22.0 / 64.0 / 64 | 311 | 0 | 5908 |
| AREA05/group3 | künstliches Debugmenü | 176 | 0 / 22.0 / 64.0 / 64 | 311 | 0 | 5908 |
| AREA06/group1 | künstliches Debugmenü | 180 | 0 / 338.0 / 366.0 / 379 | 4059 | 12 | 16680 |
| AREA09/group1 | künstliches Debugmenü | 163 | 0 / 316.0 / 317.0 / 321 | 3228 | 13 | 15552 |
| AREA09/group2 | künstliches Debugmenü | 164 | 0 / 14.5 / 15.0 / 15 | 46 | 1 | 1068 |
| AREA13/group1 | künstliches Debugmenü | 188 | 0 / 185.0 / 219.0 / 223 | 1517 | 1 | 11260 |
| new_game | normale Inputs | 921 | 0 / 419.0 / 430.0 / 431 | 2102 | 16 | 21640 |

**Gemessen: 5.757 Tabellen insgesamt**, darunter 906 Bootstrap-, 1.068 normale Newgame-Input- und 204 Debugmenü-Tabellen sowie 3.579 Tabellen aus zwölf künstlichen Testfenstern. 921 Tabellen der normalen Inputfolge erfüllen das Gameplay-Flag. Beobachtet wurden außerdem 257 CD-Read-, 2.073 VRAM-Upload- und 122 benannte Lader-/Ressourcenaufrufe; 1.314 beobachtete Objektpool-Allokationsrückgaben waren erfolgreich. Dies ist keine vollständige Lebenszeit-/Heapmessung.

[coverage_master.json](coverage_master.json) führt **alle 134 Loadergruppen** einzeln auf: 12 mit beobachteten HLE-Gameplaytabellen und 122 ausdrücklich `not_examined`. Nur AREA00/Gruppe1 enthält die normale Newgame-Inputfolge; die übrigen Beobachtungen sind künstliche Debugzustände. Die Liste enthält je Gruppe beide Flags und die jeweilige Stichprobengröße.

**AREA13-Abgrenzung:** Untersucht wurde AREA13/Loadgruppe1 = Debug-Section0. Der offene Phase-0-Punkt AREA13/Section1 entspricht **Loadgruppe2 und bleibt ausdrücklich nicht untersucht**. AREA15 und der Übergang AREA18/Section0 → AREA01/Section5 bleiben ebenfalls offen.

`Machine.draw_packets` erhöht `frame_count` einmal pro Aufruf und ruft anschließend genau einmal `on_draw` auf. Sowohl `h_draw_otag` als auch `h_draw_otag_env` benutzen diese Funktion. Es gibt keine nachgewiesene Zuordnung jeder Tabelle zu einem eindeutigen Videobild oder Logikschritt; `event=frame` und `frame` im Rawformat sind historische Bezeichnungen für den **Tabellenzähler**. `DrawPrim` wird dabei nicht als Tabelle gezählt.

## Originaler Simulationstakt

**Quellcodebasiert/berechnet:** `main.c` wählt `MODE_PAL`, setzt `setDrawSyncParams(1,1)`, führt Tasks aus, wartet auf DrawSync und mindestens den konfigurierten VBlank-Zähler, flippt und ruft `tickTaskTimers` auf. `vblankHandler` zählt VBlanks. `gameMainTask` ruft nach jedem Dispatch `ThreadWaitFrames(1)`; `tickTaskTimers` weckt diesen Task nach einer Hauptschleife.

Damit ist ein Simulationsschritt an eine fertiggestellte Hauptschleife gebunden. Bei Fertigstellung innerhalb eines PAL-Feldes ist der **nominelle** Takt 50 Schritte/s. Wenn die Arbeit mehrere Felder braucht, belegt dieser Code keinen festen 50-Hz-Catchup. Tatsächlich erreichte Original-Worst-Case-Schritte/s bleiben unbekannt. Die HLE-Instruktionskadenz ist kein Ersatz für diese Messung. Phase 1 muss die ursprüngliche Reihenfolge und Warte-/Timersemantik prüfen, bevor Simulation und 25-FPS-Bildausgabe entkoppelt werden.

## Reproduktion

Die Case-sensitive-Umgebung wurde ohne Änderungen an der Originalextraktion erstellt:

```sh
hdiutil create -size 6g -type SPARSEBUNDLE -fs 'Case-sensitive APFS' -volname TombiPhase0B reference/phase0b-case-sensitive.sparsebundle
hdiutil attach reference/phase0b-case-sensitive.sparsebundle -nobrowse
git clone --no-hardlinks --no-checkout reference/Tombi-Decomp /Volumes/TombiPhase0B/Tombi-Decomp
git -C /Volumes/TombiPhase0B/Tombi-Decomp checkout --detach 354570dd193441a81a77d1f9b83fe32743942b02
mkdir -p /Volumes/TombiPhase0B/Tombi-Decomp/game_rev0
ln -s "$PWD/generated/disc" /Volumes/TombiPhase0B/Tombi-Decomp/game_rev0/fs
ln -s "$PWD/original/TOMBI.BIN" /Volumes/TombiPhase0B/Tombi-Decomp/game_rev0/disc.bin
cp -R reference/psx_tomba/include/psyq /Volumes/TombiPhase0B/Tombi-Decomp/include/tomba/psyq
/usr/bin/python3 -m venv reference/phase0b-emu-venv
reference/phase0b-emu-venv/bin/python -m pip install -r reports/runtime/reference_requirements.txt
```

Für den Matchingbuild die beiden macOS-Archive des old-gcc-Release 0.17 jeweils in `reference/phase0b-toolchain/gcc-2.7.2-psx` und `gcc-2.8.1-psx` entpacken; maspsx nach `reference/phase0b-toolchain/maspsx` klonen und auf den oben genannten Commit fixieren. Bei Python3.9 dessen `maspsx.py` mit `from __future__ import annotations` beginnen lassen. `mipsel-linux-gnu-binutils` bereitstellen (hier Homebrew 2.47). Keine SDK- oder Originaldateien ins Git übernehmen.

```sh
reference/phase0b-emu-venv/bin/python tools/reference_build.py build --jobs 6
python3 tools/reference_build.py audit
reference/phase0b-emu-venv/bin/python tools/phase0b_runtime.py capture --frames 300
python3 tools/phase0b_runtime.py summarize generated/phase0b/runtime/trace.jsonl --out generated/phase0b/runtime/recomputed.json
python3 tools/phase0b_runtime.py coverage
python3 -m unittest discover -s tests -p test_runtime.py -v
```

`capture --all-sections` versucht alle in Upstream `ROOM_COUNTS` gelisteten Debug-Sections und weist die dort bekannten Door-Räume explizit als nicht untersucht aus. Das ist nicht die vollständige Menge aller Loader-/Skriptzustände. `--targets 6:1,9:1` wählt eigene AREA:Loadgruppe-Paare. Referenz-/Disc-/Extraktionspfade sind CLI-Parameter. Der eingebaute Commit- und MAIN-SHA1-Check verhindert versehentliche Rev.-1-Nutzung.
