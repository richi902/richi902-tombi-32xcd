# Phase 1B.3 – md-cartram-Integration

Stand: 16.12.2026. **Implementiert und lokal gebaut; Hardwareabnahme offen.**
Der native V1-/Mega-CD-Renderpfad ist angeschlossen. Erfolgreiches Rendern über
V1/Mega-CD auf der vorgesehenen PAL-Kombination ist noch nicht nachgewiesen;
daraus folgt keine pauschale Hardwarefreigabe für Phase 2.

## Bibliothek und CPU-Integration

Release `v0.2.0-alpha`, tatsächlicher Release-Commit
`f758eb287d0a7156dfca3b956ac02b618419d95f`, fixiert in
[md-cartram.lock.json](../config/md-cartram.lock.json).
Die [öffentliche Anleitung](https://github.com/richi902/md-cartram/blob/v0.2.0-alpha/docs/INTEGRATION.md)
und die native Referenz dieses Releases sind die Grundlage. Historische CT1B-/
CT5-Commits werden nicht mehr benötigt. Quellen und Lizenzhinweise bleiben beim
sauberen fixierten Checkout; lokale Anpassungen stehen unter `src/phase1b3`.

Der Builder übernimmt R3-Startup, Bootverifier und Display aus der Referenz und
prüft den normalisierten R3-SHA-256
`deec72fe38ae36142eb765e054d04e966a6c3c1e423dc48fc2e3ee41e1d73190`.
Main, Sub und Library verwenden normal-int; SH2 ist big endian. MARS kopiert ein
32-KiB-Image statt der Referenz-4-KiB. Image-CRC, BSS-Nullung, VBRs, beide
Einsprünge und je 16-KiB-Stack sind gemeinsam angepasst. Slave greift erst nach
Masters Bereitschaft und dem ersten nativen Bootbefehl auf BSS zu.

Main-Code, Konstanten, Callees, Subimage, Staging und Stack liegen in Work RAM.
Exception-/IRQ-Fallbacks zeigen ebenfalls auf Work RAM. IRQs bleiben in dieser
Diagnose maskiert. Alle acht COMM-Wörter gehören sequenziell erst dem nativen
Bootverifier, danach exklusiv `mc_comm`; kein zweiter Protokollbesitzer.
Der alte Tombi-Epoch-/Handshake-Controller und sein Testmodell sind entfernt.
Beide Worker drainieren DMA vor ACK; Park, RV, Views und Purges laufen über die
öffentliche Bibliothek. Timeout, unbestätigtes CD-Eigentum und Restorefehler
enden in HOLD ohne erzwungenen Buswechsel. BASE bleibt unabhängig.

## Cartridge-RAM und Ressourcenpfad

`tombi_ram_start` verwendet `mc_boot_init_v1`, 16 Banken, tatsächliche ROM-Größe
inklusive Padding und Ausschlussmaske **0**. Bank-4-Sperre, Acht-Banken-Limit
und historische individuelle Extents sind entfernt. Bei 1 MiB ROM sind bis zu
7 MiB konfigurierbar; die Arena erhält ausschließlich `initialized_bytes` nach
der kurzen read-only Prüfung. Das ist keine vollständige Schreibqualifikation.
A aktiviert vor Assets restaurierende Proben in Bank 2 `$7F000..$7FFFF` und
Bank 8 `$00000..$00FFF`, sofern diese Bereiche initialisiert wurden. Kein
vollständiger Schreibtest bei jedem Start.

Aktiver Ladepfad:

```text
Mega-CD → zwei Word-RAM-Slots → Main68k-Staging → Cartridge-Span
        → gespeicherte CRC → SH2-View / SDRAM-Arbeitscache → Rasterizer
```

Verwendet werden `mc_cd_init/bind/plan/pump/shutdown`, `mc_index_open/find`,
`mc_resource_load`, `mc_span_*`, `mc_view_open/close`, beide Purge-ACKs und die
öffentliche CRC. Ressourcen werden erst nach Verifikation und Cleanup
publiziert. `RES_CART_RAM` und `RES_MEGACD` sind für explizit aktive View-
Ressourcen freigeschaltet; keine dauerhaft behaltenen Mapperzeiger.

Die permanente RGB332-Palette wird zuerst geladen, tatsächlich vom Renderer
verwendet und bei Gebietswechsel erneut auf unveränderte CRC geprüft.
Geometrie/Texturen und danach Sprites haben Gebietslebenszeit und werden nach
Schließen aller Views in umgekehrter Reihenfolge freigegeben. SDRAM enthält
primär Code, Arbeitsdaten, Texturprefix, Zeichenlisten und Blockcache.

Die vorhandenen synthetischen Transfermuster bleiben erhalten: 12 KiB, 64 KiB,
256 KiB, 512 KiB, 1 MiB, 2 MiB und 4 MiB (CD-IDs 200–206). Der native Dienst
lädt sie vor den Szenen, prüft gespeicherte CRC und beide SH2 jeweils uncached,
cached und per SDRAM-Kopie über alle Banksegmente. Fehlende echte Kapazität
führt zu gekennzeichnetem SKIP, niemals zu einer künstlichen Arena-Begrenzung.
Für alle sieben ausgeführten Fälle muss die PASS-/SKIP-Anzeige `007F0000` sein.

## Originalressourcen und Renderer

Originaldaten bleiben ausschließlich in ignorierten lokalen Verzeichnissen.
Die bestehende Phase-0-Extraktion und validierten Parser werden wiederverwendet;
keine erneute vollständige Disc-Analyse. Eingangsidentität und Dateihashes
werden geprüft. Die lokale ISO9660-CD enthält `RES.MCR;1` bei LBA 32.

| Bestand | Quellpolygone | Konvertierte Dreiecke | Materialtexturen | Statisch aufgelöste SPR-Frames / Gesamt |
|---|---:|---:|---:|---:|
| Synthetische Szene | 1000 Dreiecke | 1000 | 2 inkl. Diagnosemarker | synthetischer Marker |
| AREA00/1, Basisgruppe + Gruppe 1 | 3721 | 6868 | 71 | 523 / 1539 |
| AREA06/1, Basisgruppe + Gruppe 1 | 6910 | 11226 | 19 | 249 / 716 |

Alle statischen WMD-Polygone dieser Gruppen werden übernommen, ohne Ausschnitt
oder Geometrievereinfachung. Originale Vertexpositionen bleiben erhalten;
Quads werden trianguliert. Alle Materialien der beiden Szenen sind konvertiert,
kein vorheriger 31-Material-Fallback. Texturen nutzen die bestehenden
32×32/RGB332-Profile; Beleuchtung bleibt die bisherige vereinfachte Darstellung.
Die Kamera ist fest. Objektplatzierung, Animation, Originalkamera, Audio,
Semitransparenz und Laufzeit-CLUT-/Page-Umschaltungen sind keine Spielportierung
dieser Phase. Statisch nicht auflösbare SPR-/WPP-Abhängigkeiten werden nicht
erraten: 1016 bzw. 467 Frames bleiben ausdrücklich ungelöst.

Die Sprite-Banken enthalten alle statisch aufgelösten Frames als deduplizierte
32×32/RGB332-Vorschaudaten mit Frame-/Tile-Verzeichnis (`TSP3`), 291 bzw. 77
Tiles. Sie werden bei aktivem Gebiet vollständig nach Cartridge-RAM geladen;
die Diagnose zeigt bis zu acht Tiles. Das ist kein Nachweis richtiger
Spielfigurenplatzierung oder Animation.

Der Renderer vergleicht ROM, SDRAM-Stream, direkten Cartridge-Zugriff,
Cartridge mit SDRAM-Blockcache sowie CD-geladene Cartridge-Daten. Identische
Szenen erhalten je drei Frames. Beide Worker müssen die vollständige
Dreieckszahl melden und tatsächlich Pixel schreiben. Die Framebuffer-CRCs aller
Modi müssen gleich sein. Globale Tiefenreihenfolge für die feste Kamera bleibt
über Bank-/Auftragsgrenzen erhalten; 32-Byte-Records verhindern geteilte
Dreiecke an Bankgrenzen. Kein Mapperwechsel innerhalb des Rasterizers.

SDRAM STREAM ist ein begrenzter Blockpfad, keine vollständige SDRAM-Residenz
des ganzen Gebiets. Texturen liegen in allen Modi im gemeinsamen Arbeitscache.
Der 32-KiB-Geometriecache kann beim vollständigen sequentiellen Durchlauf
überlaufen; null Hits sind möglich. Aufgezeichnet werden Frame-/Lade-FRT,
nominale FPS/µs mit regionalem CPU-Takt, Min/Max, CPU-Zeichenticks, Arena-Peak,
tatsächliche Bankauswahländerungen, Views, Cache-Bytes/Hits/Misses und CRC.
Framezeiten enthalten Diagnose-CRC und Präsentation; CPU-Zeichenticks sind
separat. **Keine realen Hardware-Performancewerte liegen vor.**

## Tatsächlich gebaute Artefakte und Reproduzierbarkeit

Beide Sets stehen lokal in:

- `build/phase1b3/synthetic/`
- `build/phase1b3/original-private/`

Je Set wurden tatsächlich gebaut und geprüft:
`TOMBI-P1B3-BASE.32x`, `TOMBI-P1B3-CARTRAM.32x`,
`TOMBI-P1B3-CDRAM.32x`, `TOMBI-P1B3-DATA.CUE` und
`TOMBI-P1B3-DATA.bin`. Keine umbenannten BASE-Platzhalter für RAM/CD.
BASE bleibt in beiden Sets synthetisch und unabhängig von md-cartram.
CARTRAM/CDRAM sind jeweils exakt 1.048.576 Byte inklusive Padding; BASE 57.344.

Die Wiederholungsbuilds beider Sets waren für alle drei ROMs, CUE und Track
bytegleich, mit derselben Toolchain im selben Workspace. Maps und ELF-Dateien
sind lokal vorhanden. Zusätzlich sind echte Main-/SH2-/Sub-Linkermaps als
Metadaten unter `reports/phase1b3/*.map` exportiert; keine Assetbytes.

- [SHA-256 aller primären Hardwareeingaben](phase1b3/SHA256SUMS)
- [Reproduzierbarkeit synthetisch](phase1b3/synthetic-reproducibility.json)
- [Reproduzierbarkeit privat](phase1b3/original-private-reproducibility.json)
- [Physische Speicherbudgets](../docs/PHASE_1B3_MEMORY.md)
- [Maschinenlesbare Budgets](phase1b3/memory_budget.json)
- [Main-Map, privates CDRAM](phase1b3/original-private-cdram-main.map)
- [SH2-Map, privates CDRAM](phase1b3/original-private-cdram-sh2.map)
- [Mega-CD-Submap](phase1b3/original-private-sub.map)

Werkzeuge: `build_phase1b3.py`, `check_phase1b3.py`,
`check_phase1b3_repro.py`, `check_phase1b3_host.py`,
`check_phase1b3_emulator.py`, `report_phase1b3.py`. Ablauf und lokale
Security-Eingabe: [Hardwareanleitung](../docs/HARDWARE_TEST_PHASE_1B3.md).

## Getrennte Nachweise und Abschlussstatus

| Art | Befund | Grenze |
|---|---|---|
| Host | 105 Tests grün; ASan/UBSan für native C-Modelle | keine MMIO-/Hardwarequalifikation |
| Host | 7-MiB-Modell, ROM-Padding, Bank 4, Ausschlüsse, Restore, Fehler-Cleanup/LIFO, MCR1/ISO, alle Transfergrößen und Renderer-Backends geprüft | Modell |
| Host privat | lokale CD mit beiden vollständigen Gebieten und Sprite-/Transferbanken geladen, gespeicherte CRC und Renderer geprüft | keine tatsächliche CD/32X-Ausführung |
| Emulator PAL | unabhängige BASE beendet alle 40 Fälle; Completion-Marker und Ergebnisbildschirm beobachtet | keine Hardware-FPS ableiten; FRT im Core teilweise ohne brauchbare Werte |
| Emulator PAL | R3, M_OK/S_OK, beide Image-/SDRAM-Proben bis native Kapazitätsdiagnose erreicht | PicoDrive-Core ohne passendes V1-RAM-Modell |
| Emulator PAL | CARTRAM/CDRAM terminal: Status 5, Phase 2, Kapazität 0, fehlgeschlagene Maske `FFFC`, kein HOLD | erwarteter Negativtest; **kein positiver RAM-/CD-Rendernachweis** |
| Reale PAL-Hardware | noch kein Test durchgeführt | RAM, Mega-CD, sichtbare Übereinstimmung, Zeiten und Peaks offen |
| Reale NTSC-Hardware | zurückgestellt | nur architektonisch und Hostmodell berücksichtigt |

Zusammengefasste Nachweise: [verification.json](phase1b3/verification.json).
Emulatormetadaten: [emulator.json](phase1b3/emulator.json). Verwendeter Core:
`1890c2932234c9d30f4cd3851d02228baae8f09e`. Er gehört nicht zum ROM und ist keine
Buildvoraussetzung. Screenshots, Dumps und Logs bleiben lokal unter `build/`.

Damit sind Bibliothek, native Dienste, Backends, Konvertierung, Hardwareinputs
und automatisierte Host-/Buildprüfungen vorhanden. Der verbleibende
Abnahmeblocker ist der positive native V1-/Mega-CD-Lauf einschließlich beider
Gebiete auf der genannten PAL-Hardware. Die vorbereitete Hardwaretestfolge
ersetzt diesen Befund nicht. Originalressourcen wurden nicht in öffentlich
Git-geeignete Dateien übernommen; der Repository-Audit ist unter [REPOSITORY_SAFETY.json](phase1b3/REPOSITORY_SAFETY.json) abgelegt (PASS).
