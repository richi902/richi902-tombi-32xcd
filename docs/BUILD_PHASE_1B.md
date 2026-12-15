# Reproduktion Phase 1B

Toolchains wie in BUILD_PHASE_1A.md; Git/Netzwerk für den fixierten öffentlichen
Bibliothekscheckout. Kein erneutes Disc-Extrahieren erforderlich.

```sh
export SH_PREFIX="$HOME/.local/opt/sh-elf/bin/sh-elf-"
make phase1b-test
make phase1b
python3 tools/build_phase1b.py --original --disc generated/disc
```

BASE liegt unter `build/phase1b/base/TOMBI-P1B-BASE.32x`, private Originalausschnitte
unter `build/phase1b/original-private/`. SH2-/Main68k-Maps, ELFs, SHA256SUMS und
Buildmetadaten stehen daneben. Originalumfang entspricht weiterhin Phase 1A.
Abhängigkeitsarchive/Submodul: `reference/md-cartram/build`. Die Archive haben
normal-int-ABI und sind nicht mit dem bestehenden `-mshort`-Dienst zu mischen.

Der Standardbuild erzeugt zusätzlich `build/phase1b/media-synthetic/` mit eindeutig
synthetischen Transferfällen von 12 KiB bis 4 MiB. Dies ist kein Originalspielmedium.

MCR1-Datenmedium aus bereits konvertierten lokalen Binärressourcen:

```sh
python3 tools/phase1b_media.py build/my-resources.json
```

Manifest ist eine JSON-Liste mit `id`, `type`, `path` (relativ zum Manifest) und
optional `alignment`. Ressourcen müssen gerade Länge und eindeutige IDs haben.
Ausgabe: `build/phase1b/media-private/TOMBI-P1B-DATA.CUE`, Datentrack und SHA256SUMS.
MCR1 liegt bei LBA 0 des MODE1/2048-Tracks (anwendungseigenes Layout, kein ISO9660,
keine Boot-CD). Transport muss Basis-LBA und Sektoranzahl explizit erhalten.
Noch kein Originalgebiet-Binärserializer und kein erfolgreicher optischer Test.
CARTRAM/CDRAM-ROMs werden bis zum sicheren Laufzeitpfad nicht erzeugt.
