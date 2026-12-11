# Analyse und spätere Build-Grundlage

## Voraussetzungen

Python **3.10 oder neuer**, Git und optional Make. Die Phase-0-/0B-Analysewerkzeuge verwenden nur die Python-Standardbibliothek. Entwickelt unter macOS ARM64. Der ergänzte native Phase-1A-Build benötigt SH2-/m68k-Compiler; Anleitung und Diagnose-ROMs: [BUILD_PHASE_1A](BUILD_PHASE_1A.md). Keine vollständige Spiellogik.

Vor Verarbeitung von Daten muss gelten:

```sh
git check-ignore original/TOMBI.BIN original/TOMBI.CUE generated/disc reference/Tombi-Decomp
```

Alle vier Pfade müssen als ignoriert erscheinen. `original/`, `generated/` und `reference/` niemals mit `git add -f` hinzufügen. Geschützte Daten nie in Issues, Releases, Anhänge oder Remote-Repositories übertragen.

## Disc-Analyse

```sh
python3 tools/analyze_disc.py original/TOMBI.CUE --out reports/disc --extract generated/disc
```

Das Ziel der Extraktion muss ein Unterverzeichnis von `generated/` sein. Bestehende extrahierte Dateien werden nicht überschrieben; für Wiederholung ein neues Ziel wie `generated/disc-rerun` wählen. Bei Fehler kann ein unvollständiges Extraktionsziel zurückbleiben; nur ein erfolgreicher Lauf erzeugt den vollständigen Metadatenbericht. Ein Fehlerziel vor weiterer Nutzung prüfen oder ein neues Ziel wählen.

Alternative Eingaben:

```sh
python3 tools/analyze_disc.py original/disc.iso --out reports/iso
python3 tools/analyze_disc.py original/TOMBI.BIN --out reports/bin
python3 tools/analyze_disc.py original/extracted --out reports/extracted
```

BIN ohne CUE kann keine vollständige Trackstruktur beweisen. CUE unterstützt ein Datentrack und zusätzliche Audiotracks, separate oder gemeinsam referenzierte BINs sowie INDEX-01-Offsets. Unterstützte Modi: MODE1/2048, MODE1/2352, MODE2/2352 und AUDIO. Andere Modi, Multi-Extent-/interleaved ISO-Dateirecords, widersprüchliche Endianfelder und gefährliche Pfade werden mit Fehler abgebrochen. Kein Joliet/UDF/CHD/ECM und keine ECC-/EDC-Reparatur.

Die 2048-Byte-Sicht des ISO-Dateisystems ist bei XA Form 2 unvollständig. Solche Dateien erhalten zusätzlich eine bytegenaue `.sectors2352`-Datei mit ihren Rohsektoren. Für vollständige Audio-/Filmdaten immer BIN/CUE und diese Begleitdateien erhalten. Eine bereits auf 2048 B/Sektor reduzierte ISO kann verlorene XA-Nutzdaten nicht wiederherstellen. Der Bericht weist Form-2-Dateien aus; ISO-Ausgangsdaten ohne Rohsektoren sind hinsichtlich XA-Vollständigkeit unbekannt.

## Ressourcen, Streams und Quellen

```sh
python3 tools/analyze_resources.py generated/disc --manifest reports/disc/files.json --out reports/resources
python3 tools/analyze_streams.py generated/disc --out reports/streams
python3 tools/analyze_audio.py --input generated/disc/SOUND --output reports/audio
python3 tools/analyze_transitions.py generated/disc
python3 tools/summarize_resource_pressure.py
python3 tools/audit_sources.py
python3 tools/check_memory_budget.py --csv reports/memory_budget.csv
```

Der Ressourcenlauf erfordert das zu **derselben** Extraktion gehörende ISO-Manifest (Dateinamen, LBA, Hashes). Er liest GAM und Loadlisten, validiert bekannte Ressourcensätze und führt Fehler explizit auf. Er führt keine MIPS-Dateien und keinen fremden Interpreter aus. Vor Änderungen an Formaten synthetische Tests ergänzen und Decoderfehlerzahl vergleichen.

Quellen-Checkouts reproduzieren: [LICENSES_AND_SOURCES.md](LICENSES_AND_SOURCES.md). `audit_sources.py` liest lokale Git-Objekte, lädt keine Referenzen selbst nach und kennzeichnet fehlende Checkouts. Der primäre Checkout benötigt für eine vollständige Arbeitskopie ein case-sensitives Dateisystem. Die fixierten Commits in `reports/sources.json` gelten für diesen Analysestand.

`check_memory_budget.py --strict` liefert für den absichtlich überbelegten CD-only-Stressentwurf Exitcode 1. Der normale Prüflauf validiert das Modell und benennt die Überläufe; er bestätigt keine reale Speicherpassung.

## Überprüfen und erneut ausführen

```sh
make test
make analyze
make safety
python3 tools/verify_reproducibility.py
python3 tools/write_provenance.py
```

`make analyze` setzt die lokale Extraktion und Referenz-Checkouts voraus; es extrahiert nicht erneut. Abweichende Eingaben: `make analyze DISC=original/disc.iso EXTRACT=generated/andere-disc`. Passende Revisionen müssen im Ressourcenparser unterstützt und neu nachgewiesen werden. Für andere Revisionen keine Rev.-0-Adressen übernehmen.

Die Prüfungen verwenden synthetische Bytes ohne Originalassets. Sie prüfen ISO/BIN/CUE, Trackoffsets, Form-2-Erkennung, Pfadsicherheit, beschädigte Eingaben, GAM-Rückreferenzen, Ressourcenvarianten und die getrennten Speicherpools. Die vollständige lokale Disc wird zusätzlich durch die Analyseprogramme verarbeitet. [VALIDATION.md](../reports/VALIDATION.md) hält tatsächliche Ergebnisse und Grenzen fest.

## Nativer Phase-1A-Build

`make phase1a` erzeugt synthetische Diagnose-ROMs, `make phase1a-original` private Rev.-0-Ausschnitte. Der Build erzeugt SH2-/68000-ELFs, Linkermaps, Speicherwerte und SHA-256-Prüfsummen und begrenzt das ROM auf 4 MiB. Details in [BUILD_PHASE_1A](BUILD_PHASE_1A.md). Die Phase-0B-Berichte halten separat den damaligen byteidentischen Original-Referenzbuild fest; der Zielrenderer ist eine neue Implementierung.
