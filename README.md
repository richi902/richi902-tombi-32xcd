# Tombi! PAL → Sega 32X + Mega-CD

Technische Analyse, nativer Renderer und Phase-1B.3-Ressourcenintegration der lokal bereitgestellten **SCES-01330 Rev. 0**. Keine vollständige Spiellogik oder Vollportierung.

**Phase 1B.3:** md-cartram v0.2.0-alpha mit R3-/Dual-SH2-/Mega-CD-Dienst integriert, unabhängige BASE und echte CARTRAM/CDRAM-Artefakte gebaut. Vollständige statische Gebietsgeometrie und verfügbare statische SPR-Daten liegen auf einer lokalen Daten-CD. 105 Hosttests grün; positive V1-/CD-Hardwareabnahme offen. [Aktueller Status](docs/PROJECT_STATUS.md) · [Bericht](reports/PHASE_1B3_REPORT.md) · [Build/Hardwaretest](docs/HARDWARE_TEST_PHASE_1B3.md).

**Phase 1A:** nativer SH2-Renderer, austauschbare ROM-/SDRAM-Ressourcen, fünf private Originalausschnitte und synthetische Testdaten, vier Grafikprofile, drei CPU-Modi und interaktive Hardwarediagnose. ROMs und echte CPU-Linkermaps lassen sich lokal erzeugen. **Hardwarequalifikation und 20/25-FPS-Nachweis stehen aus.** [Ergebnisbericht](reports/PHASE_1A_REPORT.md) · [Build](docs/BUILD_PHASE_1A.md) · [Hardwaretest](docs/HARDWARE_TEST_PHASE_1A.md) · [Renderer](docs/RENDERER_ARCHITECTURE.md) · [Backends](docs/RESOURCE_BACKEND.md) · [Controller](docs/CONTROLLER_MAPPING.md).

[Phase-0B-Bericht](reports/PHASE_0B_REPORT.md) · [Phase-0-Bericht](reports/PHASE_0_REPORT.md) · [Analyseanleitung](docs/BUILD_AND_ANALYSIS.md) · [Speicherbudget](docs/MEMORY_BUDGET.md) · [Quellen und Lizenzen](docs/LICENSES_AND_SOURCES.md)

Phase 0B: **26/26 unabhängig gelinkte Programme byteidentisch**, Original-MIPS-Ausführung im HLE mit getrennten normalen Eingaben und 12 künstlichen Testzuständen; nativer ARM64-Portbuild blockiert. **227 WMD-Blöcke in drei Layouts bytegenau rückgewandelt**, 134 Ladegruppen/329 synthetische Sichtzellen und 11 Offline-Vergleichsansichten. Die großen Geometrieabschnitte überschreiten weiterhin 32–64 KiB einschließlich Prefetch und Verwaltung. Eingereichte GP0-Polygone sind keine nach Verdeckung sichtbaren Polygone. [Laufzeit](reports/runtime/RUNTIME_REPORT.md) · [Geometrie](reports/geometry/GEOMETRY_REPORT.md) · [Streaming](reports/streaming/STREAMING_REPORT.md).

Gemessen beziehungsweise aus validierten Strukturen berechnet: 2.287 Discdateien, 20 Gebietsverzeichnisse, 816 erfolgreich entpackte GAM-Container und 17.199 Laderessourcen über neun gespeicherte Varianten. `AREA06` enthält die größte erfasste Geometriegruppe: 6.910 Polygone bei 327.132 WMD-Bytes. Dateibestand, expandierter Container und gleichzeitig belegter Laufzeitspeicher werden getrennt ausgewiesen.

Vorläufiger Versuchsfavorit ist ein **maximal 4-MiB-Modul mit echtem Mega-CD** und vorberechneter statischer Geometrie/Sichtbarkeit. Reine 32XCD bleibt Vergleichskandidat. 320×224 passt in 8 bpp in jede Framebufferbank; 16 bpp überschreitet die Bankkapazität. Reale Worst-Case-Residency, Ziel-FPS und konkrete EverDrive-Kompatibilität sind noch offen.

## Lokal ausführen

Python 3.10+ und Git; optional Make. Statische Werkzeuge und Tests benötigen keine Python-Pakete. Die isolierte HLE-/Matching-Referenz hat eigene fixierte Voraussetzungen: [Referenzanleitung](reports/runtime/RUNTIME_REPORT.md).

```sh
python3 tools/analyze_disc.py original/TOMBI.CUE --out reports/disc --extract generated/disc
python3 tools/analyze_resources.py generated/disc --out reports/resources
python3 tools/analyze_streams.py generated/disc --out reports/streams
python3 tools/analyze_audio.py
python3 tools/analyze_transitions.py generated/disc
make test
make analyze
```

Phase 0B verwendet die vorhandene Extraktion und Metadaten weiter:

```sh
make phase0b-static PHASE0B_PRIVATE=/absoluter/pfad/ausserhalb/des/repos/frischer-lauf
make test
python3 tools/verify_phase0b.py --geometry-private /Volumes/Privat/Projects/tombi-phase0b-private/geometry-v2
```

`phase0b-static` erzeugt Konverter-, Streaming- und Viewer-Ergebnisse. Geometrie und Bilder verlangen frische externe Pfade. `phase0b-verify` prüft zusätzlich die lokal erhaltenen Referenzbuilds und Traces; dazu `GEOMETRY_OUT` auf den tatsächlich geprüften Lauf setzen. Aktuell erzeugte Vergleichsbilder: [lokaler Viewer](/Volumes/Privat/Projects/tombi-phase0b-private/viewer-v2/index.html). Die synthetische Fahrt wird nicht als Gameplaypfad ausgegeben.

Extraktion verweigert das Überschreiben bereits vorhandener Ressourcendateien. Für Wiederholung `--extract generated/disc-rerun` und die passenden Folgepfade verwenden. ISO, BIN und extrahierte Eingaben: [BUILD_AND_ANALYSIS.md](docs/BUILD_AND_ANALYSIS.md). Referenzklone sind für den Quellen-Audit erforderlich, nicht für die eigenen Disc-/Ressourcenparser.

**Originaldateien und alle extrahierten/konvertierten Ableitungen bleiben lokal.** `original/`, `generated/` und `reference/` werden vor Extraktion ignoriert. In Git gehören ausschließlich Werkzeuge, Metadaten, Tests und Dokumentation; kein `git add -f` auf diese Ordner. Es wurde nichts hochgeladen.

## Dokumentation

| Thema | Dokument |
|---|---|
| Ziele und Nachweisarten | [PROJECT_GOALS](docs/PROJECT_GOALS.md) |
| Decompilation, Revisionen, Plattformgrenzen | [SOURCE_ANALYSIS](docs/SOURCE_ANALYSIS.md) |
| Disc-/Ressourcenformate und Abdeckung | [ORIGINAL_DATA_FORMATS](docs/ORIGINAL_DATA_FORMATS.md) |
| Verlustfreier Konverter, Sichtzellen und Offlinevergleich | [GEOMETRY_FORMAT](docs/GEOMETRY_FORMAT.md) · [GEOMETRY_VIEWER](docs/GEOMETRY_VIEWER.md) |
| Chunking, Freigabe, Prefetch und Audio-/Disc-Konflikte | [RESOURCE_STREAMING](docs/RESOURCE_STREAMING.md) |
| Rendering A–D | [RENDERING_ANALYSIS](docs/RENDERING_ANALYSIS.md) |
| Modul+CD gegenüber CD-only, Busse und DMA | [HARDWARE_ARCHITECTURE](docs/HARDWARE_ARCHITECTURE.md) |
| Getrennte RAM-Pools, statische Extreme und Zielbudgets | [MEMORY_BUDGET](docs/MEMORY_BUDGET.md) |
| Prozessoraufteilung und Kommunikation | [CPU_DISTRIBUTION](docs/CPU_DISTRIBUTION.md) |
| Musik, Effekte, Sprache und Backup-RAM | [AUDIO_ANALYSIS](docs/AUDIO_ANALYSIS.md) |
| Risiken und nächste Nachweise | [RISK_REGISTER](docs/RISK_REGISTER.md) · [IMPLEMENTATION_ROADMAP](docs/IMPLEMENTATION_ROADMAP.md) |

## Projektstruktur

- `tools/`, `tests/`: reproduzierbare Standardbibliothek-Werkzeuge und synthetische Tests.
- `reports/`: vollständige Dateiliste, Gebietstabellen, Ressourcenabhängigkeiten, Audio-/Stream-/Übergangsmetadaten, Budgets und Prüfprotokolle als Markdown, CSV und JSON.
- `config/`: versionsgebundene Identitätszuordnung mit Quellen.
- `src/native/`: Renderer, Ressourcenverwaltung und SH2-Diagnose; `src/boot/`: Startup, Linker und 68000-Dienst.
- `original/`, `generated/`, `reference/`: ignorierte lokale Eingaben, Extraktionen und Quellreferenzen.

Leere CSV-Felder/JSON `null` stehen für unbekannte Größen. Berichte unterscheiden **gemessen**, **berechnet**, **simuliert**, **geschätzt** und **unbekannt**. Erfolgreiches Parsen und bytegleiches MIPS-Linken sind kein Nachweis für 25 FPS oder vollständige Spielbarkeit. Native Referenzausführung, vollständige Ressourcen-Liveness und Zielhardwareprüfung bleiben offen.

## Phase 1B.3

Native Integration von md-cartram v0.2.0-alpha mit unabhängiger BASE,
Cartridge-/Mega-CD-Diagnose und lokalen Originalressourcen-Builds:
[Bericht](reports/PHASE_1B3_REPORT.md),
[Build und Hardwaretest](docs/HARDWARE_TEST_PHASE_1B3.md),
[Speicherbudgets](docs/PHASE_1B3_MEMORY.md).
`make phase1b3` / `make phase1b3-original`; lokale Security-Eingabe per
`SECURITY=/pfad/own.32x`. Keine Originalressourcen veröffentlichen.
Host-/Buildnachweise sind vorhanden, die PAL-Hardwareabnahme steht aus.
