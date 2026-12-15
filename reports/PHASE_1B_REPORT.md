# Phase 1B – implementierter Zwischenstand

Stand 15. Dezember 2026. **Phase 1B ist nicht abgeschlossen.** BASE und synthetisches
MCR1-Medium sind lokal gebaut. Cartridge-/CD-Rendererpfad und Hardwarequalifikation
fehlen. Keine Aussage über 7 MiB, 20/25 FPS, nativen Hardwareboot oder NTSC-Abnahme.
Vorhandene Disc-/Decompilation-/Ressourcenanalysen wurden wiederverwendet.

## Implementiert und geprüft

- md-cartram auf Commit `3e3560d501ce0df8450230ab75201c52b1a39baf` fixiert;
  reproduzierbare Beschaffung, Prüfung gegen Änderungen, Main68k-/SH2-Archive,
  Submodul und Main68k-Adapter tatsächlich gebaut. Lizenzhinweise im Checkout.
- Konservativer Startadapter mit expliziter Qualifikation, tatsächlicher gepaddeter
  ROM-Größe und Begrenzung auf acht beobachtete Banken einschließlich Reserven.
  Kein eigener Mappercode; kein implizites Kapazitäts-PASS. Noch nicht im Boot aktiv.
- Bankübergreifender CRC-Verifier über öffentliche Arena-API; 100 Wiederverwendungen
  eines Spans über physisch getrennte Banken mit Stale-Handle-Prüfung am Host.
- Kompakte 40-Fälle-Suite für fünf Lasten, ROM/SDRAM und drei CPU-Modi, Flat/Sprites.
  Gepaarte Quellen benutzen gleiche Parameter. Bestehende Ergebnisnavigation bleibt.
- Automatische 50/60-Hz-Erkennung über Main68k-Versionsregister; FPS-Nenner angepasst.
- Beide SH2 markieren freien Stackbereich und melden konservative Highwaterwerte.
- SDRAM vor Stacks 155.024 statt 216.224 Byte. Inklusive 32.768 Byte Stackreserve
  187.792/262.144 Byte, etwa 71,6 %. Framebuffer und andere Pools bleiben getrennt.
- MCR1-Generator mit Index-/Payload-CRC, Alignment, Sektorpadding und CUE. Lokales
  synthetisches Medium enthält 12/64/256/512 KiB, 1/2/4 MiB. Keine optische Messung.
- 100 Tests bestanden; Upstream-Bootsuite sowie eigener Span-/CRC-Test mit
  AddressSanitizer/UBSan. Beide Ziel-CPU-Builds und Bibliotheksbuild erfolgreich.

Lokale Artefakte:

| Datei | SHA-256 |
|---|---|
| `build/phase1b/base/TOMBI-P1B-BASE.32x` | `16f7599692fd7e583192be5ecb4b93086bbfe83f6fa3e9934a867308a5384eea` |
| `build/phase1b/media-synthetic/TOMBI-P1B-DATA.CUE` | `57214528c04f36fcba9672eaa5201fe226c04233915e14483c28b574f1e5ea81` |
| `build/phase1b/media-synthetic/TOMBI-P1B-DATA.bin` | `0327e98f26dd74967205e6aa1cabbd73fa55bd03d898e12d8198106b1b4dd653` |

Maps/ELFs/SHA256SUMS neben BASE. Gleicher wiederholter Build lieferte denselben
BASE-Hash. Hosttests prüfen Funktion, nicht SH2-Leistung.

## Offene Abschlusskriterien und konkreter Blocker

Der bestehende Main68k-Dienst hat `-mshort`-ABI und keinen bestätigten beidseitigen
SH2-Park-/Cache-/Lease-Handshake. Bibliothek und Adapter erwarten normal-int-ABI.
Darum kein sicherer direkter Anschluss durch bloßes Linken. Die öffentliche
Bibliothek liefert die Mechanismen, aber keinen projektspezifischen Dienst und
keinen nachgewiesenen nativen Bootersatz für diesen Renderer. CARTRAM/CDRAM werden
nicht als vermeintlich funktionierende ROMs ausgegeben.

Weiter offen: Main68k-Dienst mit festbreiten Nachrichten und HOLD-Recovery,
aktiver schneller RAM-Boot, explizite restaurierende Volldiagnose, CD-Mode-1-
Ladepfad/CRC/Gebietswechsel, leasegebundener Rendererzugriff, Geometriepakete in SDRAM,
permanente Ressourcen, vollständige Originalgebiete/Texturen/Sprites, echte kleinere
Texturvarianten, spezialisierte Rasterspans/Vertexwiederverwendung und zusätzliche
Bank-/Cache-/Transfermesswerte. Originalkonverter bleibt auf Phase-1A-Ausschnitte
begrenzt; keine neue vollständige Gebietskonvertierung wird behauptet.

Alle Hardwaretests stehen aus, einschließlich Stackpeaks, Regionserkennung,
Timerqualität, Startdauer, Kapazität und Performance. NTSC bleibt zurückgestellt.
Ein fertiges Originalressourcen-Datenmedium wurde nicht erstellt; das vorliegende
Medium enthält ausschließlich synthetische Transferdaten.

## Datenhygiene

Neue Builds und Medien sind ignoriert. Vorhandenes `tombi-phase0b-private/` war
nicht ignoriert und wurde ergänzt. Repository-Audit bleibt FAIL wegen bereits
in erreichbarer Git-Historie vorhandener privater Vergleichsbilder. Keine
Historie umgeschrieben, keine Assets hinzugefügt, keine Commits/Pushes ausgeführt.
Vor öffentlicher Veröffentlichung Historie und Remote-Bestand separat prüfen.
Lokaler Befund: `build/phase1b/repository-safety.json`.

## Hardwaretest und Phase 2

Konkrete Schritte: [PAL-Testanleitung](../docs/HARDWARE_TEST_PHASE_1B.md).
Zuerst BASE kalt starten, Timer gegen VBlank qualifizieren, 40 Fälle und Stackpeaks
fotografieren. Danach erst den sicheren Cartridge-/CD-Dienst entwickeln und die
getrennten ROMs abnehmen. [Build](../docs/BUILD_PHASE_1B.md),
[Integration](../docs/CARTRAM_INTEGRATION.md), [Region](../docs/REGION_SUPPORT.md),
[Speicher](../docs/PHASE_1B_MEMORY.md).

Empfehlung: Phase 2 noch nicht beginnen. Zuerst diese offenen Phase-1B-Kriterien
und einen reproduzierbaren PAL-Lauf mit mindestens 20 FPS erfüllen. Danach einen
kleinen spielbaren Gebietsausschnitt mit unveränderter Kollisionsgeometrie,
50-Hz-Simulation und verbindlichem Controllerlayout implementieren.

Pushprüfung: Die privaten Bildpfade sind ausschließlich über lokale Codex-
Checkpoint-Refs erreichbar. `git log main -- tombi-phase0b-private` ist leer;
`main` enthält diese Dateien nicht. Nur `main` wird gepusht, keine Checkpoint-Refs.
