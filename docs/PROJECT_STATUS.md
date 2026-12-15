# Projektstatus – 15. Dezember 2026

Phase 1B teilweise implementiert, **nicht abgenommen**. Bericht:
`reports/PHASE_1B_REPORT.md`. 100 Tests grün. `make phase1b` erzeugt BASE,
Bibliotheksarchive/Submodul und synthetisches MCR1-Medium mit SHA256SUMS.
SDRAM inkl. Stacks jetzt 71,6 %, kompakte 40-Fälle-Diagnose, Stackmarkierung,
automatische nominale 50/60-Hz-Erkennung.

Nächste Arbeit: normal-int-Main68k-Dienst und festbreiter SH2-Park-/Lease-/Purge-
Handshake; bestehender Dienst ist -mshort. Dann Cartridge/CD-Backend und separate
CARTRAM/CDRAM-ROMs. Aktuell nur BASE; keine qualifizierten RAM-Extents freigegeben.
Vollgebiete, echte Texturmips und Rendereroptimierung weiter offen. Keine
Hardwaremessungen. Originalanalysen nicht wiederholen.

Datenhygiene-Blocker: Repository-Audit meldet private Vergleichsbilder in bereits
erreichbarer Git-Historie. Lokaler Ordner inzwischen ignoriert, Historie nicht
verändert. Kein Upload/Commit. Vor Veröffentlichung separat lösen.

Pushprüfung: Die privaten Bildpfade sind ausschließlich über lokale Codex-
Checkpoint-Refs erreichbar. `git log main -- tombi-phase0b-private` ist leer;
`main` enthält diese Dateien nicht. Nur `main` wird gepusht, keine Checkpoint-Refs.
