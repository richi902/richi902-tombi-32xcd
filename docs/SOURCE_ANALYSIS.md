# Quellcodeanalyse – Phase 0

**Aktualisierung Phase 0B:** Der hier dokumentierte Phase-0-Stand bleibt als historische Grundlage erhalten. Inzwischen wurden alle 26 PAL-Rev.-0-Programme unabhängig byteidentisch gelinkt, der case-sensitive Checkout eingerichtet und Original-MIPS-HLE-Traces erfasst. Der native ARM64-Port bleibt blockiert. Aktueller eigener Nachweis: [Referenzbuild und Laufzeit](../reports/runtime/RUNTIME_REPORT.md), [Phase-0B-Bericht](../reports/PHASE_0B_REPORT.md).

Stand: 10.12.2026. **Gemessen** bedeutet hier am lokalen Git-Objektbestand geprüft; es bedeutet keinen erfolgreichen Nachbau oder Hardwaretest. **Berechnet** sind daraus abgeleitete Größen. **Geschätzt** sind Portierungsentscheidungen. **Unbekannt** bleibt unabhängig nicht bestätigtes Laufzeitverhalten. Reproduzierbare Bestandsaufnahme: `python3 tools/audit_sources.py`; Ergebnisse in [sources.json](../reports/sources.json) und [sources.csv](../reports/sources.csv).

## Verfügbarkeit und tatsächlicher Stand

Alle drei angegebenen öffentlichen Repositories konnten per HTTPS geklont werden. Der Zielserver `richi902/richi902-tombi-32xcd` zeigte bei der Prüfung ein leeres Repository. Es wurde nichts hochgeladen.

| Referenz | Unveränderlicher untersuchter Commit | Gemessener Bestand | Aussage und Grenze |
|---|---|---|---|
| [Tombi-Decomp](https://github.com/afsenovilla/Tombi-Decomp/tree/354570dd193441a81a77d1f9b83fe32743942b02) | `354570dd193441a81a77d1f9b83fe32743942b02` | 12.703 versionierte Dateien; 11.671 `.c` über alle Versionen und Ports | Umfangreichste Quelle; matching C, Daten-/Symboltabellen, nativer PC-/Android-/3DS-Port, Parser. Dateianzahl ist kein Vollständigkeitsmaß. |
| [psx_tomba](https://github.com/hansbonini/psx_tomba/tree/a95a0de582e6fa2410ada43e1b6218f7b5870d12) | `a95a0de582e6fa2410ada43e1b6218f7b5870d12` | 794 Dateien; 290 `.c`; 6 Submodule | Eigenständige Decompilation, PAL-/NTSC-Konfigurationen. README-Fortschrittstabelle vom 14.10.2026: 38,3 % insgesamt, 78 % Hauptspiel; **Upstream-Angabe**, nicht aktuelle eigene Messung. |
| [TombaRecomp](https://github.com/mstan/TombaRecomp/tree/f9b9ba25271726b8e4de8d6a9f04e5b334568f53) | `f9b9ba25271726b8e4de8d6a9f04e5b334568f53` | 440 Dateien; 42 `.c`; 2 Submodule | Konfigurationen, Native-Hooks, Tests und AOT-Buildintegration. Generierter Spielcode wird erst lokal aus der Disc erzeugt; PS1 GPU/SPU/GTE werden vom Framework simuliert. Kein fertiger Sega-Port. |

Die primäre [README](https://github.com/afsenovilla/Tombi-Decomp/blob/354570dd193441a81a77d1f9b83fe32743942b02/README.md) nennt vollständig gematchte PAL-Rev-1-, US- und JP-Retailversionen. Im eingecheckten `docs/progress.json` stimmen `matched` und `game` sowie Funktionszähler für alle 24 dort aufgeführten Nebenprogramme überein; das ist **gemessene Konsistenz eines Upstream-Berichts**, kein erneuter Bytevergleich. Es gibt C-Dateien und Symboltabellen für alle identifizierten Gebiets-Overlays; AREA07/12 verwenden gemeinsame Varianten, AREA15 hat kein eigenes X-Overlay. Ein Spielverlauf durch alle Ereignisse wurde hier nicht ausgeführt.

### Lokale PAL-Revision ist entscheidend

Die Disc wurde in der Hauptanalyse als **SCES-01330 Rev 0** identifiziert: `MAIN0.EXE` SHA-1 `118459cef9b3747f57b13a498c475ffb8ab512ec`, Bootdatei SHA-1 `1d98c6595a49bd8063c906221df1eaa854964cb1`. Die Hashes passen exakt zu `psx_tomba/config/sces_013.30/{main0,sces_013.30}.yaml` und zum dedizierten Ziel `sces01331r0` des primären Repositories. Der Name dieses Ziels ist kein Beleg für eine andere Disc-ID: beide PAL-Serien teilen MAIN-Code.

[docs/REV0.md](https://github.com/afsenovilla/Tombi-Decomp/blob/354570dd193441a81a77d1f9b83fe32743942b02/docs/REV0.md) beschreibt einen eigenen Rev-0-Port (`-DPORT_VERSION=rev0`), 99,60 % gematchten Code, 3.666/3.684 Funktionen sowie byteidentisch verlinkte 26 Programme (**Upstream-Angaben**; verbleibender ASM-Anteil erklärt den Unterschied zwischen Linkgleichheit und C-Matching). `tools/game_library.py:63` setzt Rev 0 auf `supported=True`; `port/tools/portver.py` enthält das Profil und den passenden Hash. Dagegen behaupten ein Kommentar und die Meldung in `tools/extract_data.py:34,306` noch, Rev 0 sei nicht unterstützt. Diese Aussage ist gegenüber den neueren Profilen und Tests veraltet; der generische Rev-1-Build bleibt ungeeignet.

Rev 0 lädt X-Overlays laut Profil bei `0x800E7B28`, Rev 1 bei `0x800E8028`; GAME liegt bei `0x8009C450` statt `0x8009C960`. Rev-1-Adressen und Fortschrittszahlen dürfen nicht unverändert auf die lokale Disc übertragen werden. Die lokale Rev-0-Buildgleichheit und die behaupteten 96-Raum-/15.000-Frame-Tests wurden hier **nicht** erneut ausgeführt.

### macOS ARM64

Die Python-Analysewerkzeuge dieses Projekts benötigen nur die Standardbibliothek. Die Upstream-Ports sind nicht automatisch macOS-ARM64-native: der klassische PC-Port verwendet 32-Bit-Zeiger und i386; die arm64-Route verwendet wasm2c. `port2/CMakeLists.txt` zeigt zusätzliche Generatoren, SDL und plattformspezifische Werkzeuge. Für einen Matching-Build fehlen hier die ursprüngliche MIPS-Toolchain und lokal eingerichtete PSY-Q-Header. Der Import selbst meldet eine Kollision `src/Rand.c`/`src/rand.c` auf dem üblichen macOS-Dateisystem; Git-Objekte bleiben vollständig, der Arbeitsbaum ist dadurch nicht sauber. Für Nachbauten ein case-sensitives Volume benutzen. Der Quellen-Audit liest den Git-Baum und meldet die Kollision ausdrücklich.

## Subsysteme und Portierungsgrenzen

Pfade beziehen sich auf den oben fixierten primären Commit. Die Hexadressen in `// FUNC` der Standarddateien sind überwiegend **Rev-1-Referenzadressen**, keine lokale Rev-0-Messung. Die Zuordnung ist durch Lesen der genannten Funktionskörper geprüft; eine vollständige dynamische Aufrufgraphanalyse ist offen.

| Bereich | Konkrete Einstiegspunkte unter `src/` | Portierungsbewertung |
|---|---|---|
| Hauptschleife / Timing | `main.c`, `gameMainTask.c`, `ThreadWaitFrames.c`, `tickTaskTimers.c`, `vblankHandler.c` | PAL-Initialisierung, Taskwechsel, VBlank-Zähler, DrawSync und Flip ersetzen; Zustandsreihenfolge erhalten. |
| Spiellogik / Levelzustand | `gameStateDispatcher.c`, `gameplayStateDispatcher.c`, `areaMode2Handler.c`, `areaMode4Handler.c`, `areaMode5Handler.c`, `areaMode6Handler.c` | Zustandsautomaten grundsätzlich übernehmbar; globale Speicheradressen, Ressourcenzeiger und Hooks abstrahieren. |
| Spieler | `updatePadInput.c`, `playerStepWalk.c`, `playerStepJump.c`, `playerEventModeDispatch.c` | Feste Schrittfolge und Integerarithmetik bewahren; Joypad-Bitmasken auf Sega-Eingaben abbilden. Player-Code liegt teilweise im X-Overlay und wird zwischen Gebieten dupliziert. |
| Gegner-KI | `updateA00KomaPigSpawner.c`, `enemyPickActionByPlayerDistance.c`, `src/x003/wingedForkPigContact.c` | Objekt-/Handlerzustände wiederverwendbar; keine Annahme eines zentralen, hardwarefreien KI-Moduls. |
| Kollision | `processObjectCollisions.c`, `getCollisionPlaneAt.c`, `testCollisionSegmentList.c`, `probeCollisionAtDepthA.c` | WHM ist von der WMD-Rendergeometrie getrennt; Integerdivision, Vorzeichen und Trunkierung reproduzieren. Objektkontakte und Gebiets-Hooks zusätzlich berücksichtigen. |
| Ereignisse / Quests | `getEventState.c`, `setEventStarted.c`, `setEventComplete.c`, `execCoreOpcode.c`, `initAreaScripts.c`, `scriptOpSetPlayerState.c`, `loadAreaSoundBank.c` | WSS-VM plus hart codierte Objekt-/Gebietshandler; nicht alle Ereignisse sind Skripte. GAME-Flags und Zähler vollständig erhalten. |
| Kamera / Tiefe | `updateCameraController.c`, `computeCameraMatrix.c`, `cameraFollowPlayerX.c`, `initSectionCamera.c`, `src/x003/updateAreaScroll.c` | Pfade, Drehungen, Tiefenwechsel und ereignisabhängige Steuerung müssen vor einem Bake berücksichtigt werden. GTE-/Matrixteil ersetzen. |
| Levelverwaltung | `loadCurrentArea.c`, `loadAreaListFile.c`, `loadAreaSectionResources.c`, `queueAreaSectionLists.c`, `cdLoadTask.c` | CD-Datei-IDs, Loadlisten und Overlayadressen durch eigenes Ressourcenpaket/Loader ersetzen. Semantik der Basis- und Abschnittsladungen bewahren. |
| Animation | `AnimAdvance.c`, `AnimLoadDuration.c`, `uploadSpriteFrameToVram.c`, `ObjSetAnimFromTable.c` | Animationsschritte grundsätzlich übernehmen; SPR/WPP-Auflösung und VRAM-Uploads ersetzen. |
| Rendering | `drawModel.c`, `drawModelVtx.c`, `modelDrawFT3.c`, `modelDrawGT4.c`, `drawPlayer.c` | GPU-Pakete, Ordering Table, GTE-Makros und VRAM-Adressen sind PS1-spezifisch. |
| Audio | `SoundInit.c`, `loadSoundSet.c`, `loadAreaSectionResources.c`, `startAreaBgm.c`, `openAreaBgm.c`, `cdLoadTask.c`, `SfxPlay2.c`; `port2/shims/sound.c` | SEQ-/VAB-/SPU- und XA-Abhängigkeiten; Offline-Konvertierung und Sega-Treiber erforderlich. |
| Speichern | `d0spsub2/memCardFileListStep.c`, `memCardStoreChecksum.c`, `memCardVerifyChecksum.c`; `port2/shims/card.c` | GAME-Payload separat serialisieren; PS1-Dateisystem und Icons nicht als Sega-Speicherformat übernehmen. |
| Overlays | `config/sces01331r0/`, `src/x001/` bis `src/x019/`, `src/d0spsub*/`, `src/i0nfo*/`, `port2/runtime/ovl.c` | Flache Images mit absoluten Zeigern und indirekten Calls. Neu kompilieren, Daten relocieren oder in neutrale IDs konvertieren. Rohes MIPS nicht ausführbar auf SH2/68000. |

Der historische Name `loadAreaSoundBank` ist irreführend: der Funktionskörper ruft `loadWssFile(15,N)` auf; dieses lädt `WSS_LOAD_LISTS[N]`. Es handelt sich um Ereignisskript-Auswahl, nicht um WVD-Samplebanken. Für Soundbanken führt `loadAreaSectionResources` über `loadSoundSet` zu `SOUND_SET_LOAD_LISTS`; `cdLoadTask` verarbeitet WVD und SPU-Transfers. `startAreaBgm` ruft `openAreaBgm` auf (Alias `FUN_8001ec80`), das `SsSeqOpen` mit SEQ-Slot und VAB-ID verbindet. Namen allein sind daher keine semantischen Belege. Die tatsächlichen Rev-0-Dateiabhängigkeiten werden im [Audiobericht](AUDIO_ANALYSIS.md) gesondert dargestellt.

`main.c` setzt `MODE_PAL` und `setDrawSyncParams(1,1)`; `gameMainTask` wartet mit `ThreadWaitFrames(1)`. Die Referenz ergibt einen VBlank-bezogenen Logiktakt, keine Berechtigung, die Simulation für 25 FPS zu halbieren. Die Port-Shims nennen 50 Hz PAL und getrennten 60-Hz-Audio-Sequenzer. **Geschätzt:** Phase 1 sollte 50-Hz-Logik mit 25-Hz-Bildausgabe prüfen; Worst-Case-CPU-Zeit dieser Trennung ist **unbekannt**.

## Vorhandene Software-Renderer

Der primäre native Port besitzt tatsächlich einen Software-Rasterizer: [gpu.c](https://github.com/afsenovilla/Tombi-Decomp/blob/354570dd193441a81a77d1f9b83fe32743942b02/port2/shims/gpu.c#L231) enthält `soft_tri`, `soft_rect`, `soft_line`, Texturseiten/CLUT, Farbmodulation und PS1-Blending. `gpu_backend.h` trennt Primitive vom Backend. Damit sind Referenzbilder, Konvertierungsprüfungen und das Verständnis der PS1-Semantik wiederverwendbar.

Ein direktes Übertragen ist nicht tragfähig: `vram_store[512][1024]` belegt allein **berechnet 1.048.576 B**, also viermal die komplette 32X-SDRAM-Kapazität. Widescreen-Puffer kommen hinzu; der Dreiecksrasterizer verwendet 64-Bit-Kantenprodukte und Divisionen. Es existiert keine gemessene SH2-Leistung. GTE-Matrixarithmetik unter `port2/runtime/` und `include/port_gte_inline.h` ist eine semantische Referenz, kein Hardwarebeschleuniger.

TombaRecomp verwendet ebenfalls Software- und GL-Rendering, jedoch über den als Submodul eingebundenen PSXRecomp-Laufzeitkern; das oberste Repository allein liefert diesen Renderer nicht. Seine PS1-Simulation und generierten MIPS-C-Programme erhalten große PS1-Speichermodelle. Das ist ein weiterer Referenzweg für Vergleichstests, kein Nachweis von 32X-Machbarkeit.

## Konsequenz für Phase 1

**Geschätzte Empfehlung:** Tombi-Decomp auf dem fixierten Commit als primäre semantische Referenz verwenden, ausdrücklich mit Rev-0-Profil. Asset-Konvertierung und Hardware-Schnittstellen unabhängig implementieren. Nur benötigte C-Logik nach Prüfung von Pointer-/Endian-/Integerannahmen übernehmen. Keine der drei Quellen rechtfertigt bereits eine finale 68000/SH2-Aufteilung oder eine Bildratenzusage. Unabhängiger Rev-0-Matching-Build, Referenz-Laufzeittrace, allgegenwärtige Ressourcenabhängigkeiten und realer SH2-Benchmark bleiben Nachweise vor einer Freigabe.
