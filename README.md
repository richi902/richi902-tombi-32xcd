# Tombi! PAL → Sega 32X + Mega-CD

Technische Phase-0-Analyse der lokal bereitgestellten **SCES-01330 Rev. 0**. Noch keine Spielportierung und keine freigegebene Phase 1.

[Phase-0-Bericht](reports/PHASE_0_REPORT.md) · [Analyseanleitung](docs/BUILD_AND_ANALYSIS.md) · [Gebietsbericht](reports/resources/RESOURCE_REPORT.md) · [Speicherbudget](docs/MEMORY_BUDGET.md) · [Quellen und Lizenzen](docs/LICENSES_AND_SOURCES.md) · [Audio-Abhängigkeiten](reports/audio/area_dependencies.csv)

Gemessen beziehungsweise aus validierten Strukturen berechnet: 2.287 Discdateien, 20 Gebietsverzeichnisse, 816 erfolgreich entpackte GAM-Container und 17.199 Laderessourcen über neun gespeicherte Varianten. `AREA06` enthält die größte erfasste Geometriegruppe: 6.910 Polygone bei 327.132 WMD-Bytes. Dateibestand, expandierter Container und gleichzeitig belegter Laufzeitspeicher werden getrennt ausgewiesen.

Vorläufiger Versuchsfavorit ist ein **maximal 4-MiB-Modul mit echtem Mega-CD** und vorberechneter statischer Geometrie/Sichtbarkeit. Reine 32XCD bleibt Vergleichskandidat. 320×224 passt in 8 bpp in jede Framebufferbank; 16 bpp überschreitet die Bankkapazität. Reale Worst-Case-Residency, Ziel-FPS und konkrete EverDrive-Kompatibilität sind noch offen.

## Lokal ausführen

Python 3.10+ und Git; optional Make. Keine Python-Pakete erforderlich.

```sh
python3 tools/analyze_disc.py original/TOMBI.CUE --out reports/disc --extract generated/disc
python3 tools/analyze_resources.py generated/disc --out reports/resources
python3 tools/analyze_streams.py generated/disc --out reports/streams
python3 tools/analyze_audio.py
python3 tools/analyze_transitions.py generated/disc
make test
make analyze
```

Extraktion verweigert das Überschreiben bereits vorhandener Ressourcendateien. Für Wiederholung `--extract generated/disc-rerun` und die passenden Folgepfade verwenden. ISO, BIN und extrahierte Eingaben: [BUILD_AND_ANALYSIS.md](docs/BUILD_AND_ANALYSIS.md). Referenzklone sind für den Quellen-Audit erforderlich, nicht für die eigenen Disc-/Ressourcenparser.

**Originaldateien und alle extrahierten/konvertierten Ableitungen bleiben lokal.** `original/`, `generated/` und `reference/` werden vor Extraktion ignoriert. In Git gehören ausschließlich Werkzeuge, Metadaten, Tests und Dokumentation; kein `git add -f` auf diese Ordner. Es wurde nichts hochgeladen.

## Dokumentation

| Thema | Dokument |
|---|---|
| Ziele und Nachweisarten | [PROJECT_GOALS](docs/PROJECT_GOALS.md) |
| Decompilation, Revisionen, Plattformgrenzen | [SOURCE_ANALYSIS](docs/SOURCE_ANALYSIS.md) |
| Disc-/Ressourcenformate und Abdeckung | [ORIGINAL_DATA_FORMATS](docs/ORIGINAL_DATA_FORMATS.md) |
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
- `src/`: reservierter Platz für spätere freigegebene Zielimplementierung.
- `original/`, `generated/`, `reference/`: ignorierte lokale Eingaben, Extraktionen und Quellreferenzen.

Leere CSV-Felder/JSON `null` stehen für unbekannte Größen. Berichte unterscheiden **gemessen**, **berechnet**, **geschätzt** und **unbekannt**. Erfolgreiches Parsen ist kein Nachweis für 25 FPS oder vollständige Spielbarkeit. Die unabhängige Matching- und Zielhardwareprüfung ist noch ausstehend.
