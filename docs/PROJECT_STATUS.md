# Projektstatus – 15. Dezember 2026

Phase 1B.2 teilweise implementiert, **nicht abgenommen**. Bericht:
`reports/PHASE_1B2_REPORT.md`. 101 Hosttests grün. `make phase1b2` baut echte
normal-int-BASE mit angepasstem Controller-Assembly-ABI, Maps und SHA256SUMS.
Legacy `make phase1b` bleibt getrennt. SDRAM inkl. Stacks unverändert 71,6 %.

Neu: hostgetesteter Park-/Purge-Controller mit separaten ACKs und terminalem HOLD,
16-Byte-Festbreitenmailbox. Noch kein nativer SH2-Transport/Worker/Bushandoff.
Bank 4 im Projekt-Bootadapter gesperrt. Keine freigegebenen Extents konfiguriert.

Nächste Arbeit: normal-int-Dienst an Library anbinden, RAM-Residenz für alle
Callees/Konstanten/Interruptziele/Submodul/Stack prüfen, beide SH2-Worker und
Cache-through-Transport anschließen. Dann Arena/Lease/CD-Backend und echte
CARTRAM/CDRAM-ROMs. Öffentlich dokumentierter CT5-Commit nicht abrufbar;
Startupquellen und genaue 12-KiB-Extents in Bank 2/8 fehlen. Keine Hardwaretests.
Originalanalysen nicht wiederholen. Keine Spielportierung beginnen.

Datenhygiene: aktueller Audit PASS (305 erreichbare Objekte, keine erkannten
Verstöße). Frühere Checkpoint-Ref-Warnung ist kein aktueller Befund. Keine
Historienumschreibung, kein Commit/Upload, keine Remote-Inhaltsprüfung.
