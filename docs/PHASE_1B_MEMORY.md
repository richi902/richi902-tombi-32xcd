# Physisch getrennte Budgets – Phase 1B Zwischenstand

Tatsächlicher synthetischer Zielbuild, GCC SH2 14.2.0/Main68k 16.2.0:

| Pool | Belegung / Grenze | Nachweis |
|---|---:|---|
| SH2 SDRAM Code/Daten | 20.400 Byte | echte sh2.map |
| SH2 SDRAM BSS | 134.624 Byte | echte sh2.map |
| SH2 SDRAM Stacks reserviert | 32.768 Byte | Startup/Linkergate |
| SH2 SDRAM Summe inkl. Stacks | 187.792 / 262.144 Byte (71,6 %) | gelinkt + reserviert |
| Framebuffer | 72.192 / 131.072 Byte je Bank | 320×224 + Linientabelle |
| Cartridge-ROM inkl. Padding | 57.344 Byte | BASE-Dateigröße |
| Cartridge-RAM freigegeben | 0 Byte | kein aktiver Zieladapter |
| Mega-CD Program RAM | keine Laufzeitbelegung durch BASE | Submodul separat gebaut |
| Mega-CD Word RAM | keine Laufzeitbelegung durch BASE | kein CD-Dienst |
| Main68k Work RAM | Dienst/BSS bis Adresse 0xFF017E | md.map; kein Stackpeak |
| MD VRAM | bestehender HUD-/Fontpfad | keine neue dynamische Allokation |
| PCM RAM | keine Allokation | kein Audio |

Keine Addition dieser Pools zu einem gemeinsamen RAM. SDRAM vor Stacks sinkt
von 216.224 auf 155.024 Byte (61.200 Byte). Stacks bleiben unverändert reserviert,
bis Hardwarepeaks vorliegen. Neue Peaks sind Laufzeitwerte und derzeit unbekannt.
Mega-CD-/Main68k-Integrationsbudget mit Staging, Submodul, Arena und Stack fehlt
noch; separate Bibliotheksarchive sind keine Laufzeitreservierung.

## Phase 1B.2 normal-int-BASE

Tatsächliche Maps: `build/phase1b2/base/{md,sh2}.map`, Budget `build.json`.
SH2 weiterhin 155.024 Byte vor Stacks, 187.792 Byte einschließlich 32.768 Byte
Stacks (71,6 %). Main68k initialisierter RAM-Service 392 Byte, einschließlich
BSS 398 Byte. Kein CD-Staging/Submodul oder Arena im nativen RAM aktiv; dieses
Budget darf nicht als Budget einer vollständigen RAM-/CD-Integration gelten.
Handshake-Wireformat 16 Byte, noch nicht im nativen SDRAM reserviert.
