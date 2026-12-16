# Physisch getrennte Budgets – Phase 1B.3

Reale Cross-Builds, 16.12.2026. Maschinenlesbar:
[JSON](../reports/phase1b3/memory_budget.json),
[CSV](../reports/phase1b3/memory_budget.csv).
GCC Main68k 16.2.0 / SH2 14.2.0. Zahlen sind Linkerbelegung und Reservierungen,
keine gemessenen Hardwarepeaks. Pools werden nicht addiert.

| Pool | Synthetisches Set | Privates Gebietsset | Grenze / Nachweis |
|---|---:|---:|---|
| SH2 kopiertes Image inkl. Padding | 32.768 B | 32.768 B | MARS-Header / Image-CRC |
| SH2 BSS | 153.936 B | 153.936 B | sh2.map |
| SH2 Stacks reserviert | 32.768 B | 32.768 B | 16 KiB je CPU |
| SH2 SDRAM gesamt inkl. Stacks | 219.472 B (83,7 %) | 219.472 B (83,7 %) | 262.144 B |
| SH2 statisches Ende | `$0602D950` | `$0602D950` | vor Stackgrenze `$06038000` |
| Main CARTRAM Code/Konstanten | 26.824 B | 26.908 B | Work RAM ab `$FF1000` |
| Main CDRAM Code/Konstanten | 29.344 B | 29.872 B | inklusive 1424-B-Subimage |
| Main CDRAM BSS | 8804 B | 9404 B | Staging/Index/Arena/Ergebnistabelle |
| Main Stack reserviert | 8192 B | 8192 B | BSS-Ende ≤ `$FFE000` |
| Main-Staging | 4096 B | 4096 B | bereits im Main-BSS enthalten |
| MCR1-Index | 2048 B | 2048 B | bereits im Main-BSS enthalten |
| Restore-Backup | 256 B | 256 B | bereits im Main-BSS enthalten |
| Mega-CD Word-RAM-Slots | 5120 B | 5120 B | zwei 2560-B-Slots ab `$1000` |
| Mega-CD Subimage/BSS | 1424 + 28 B | 1424 + 28 B | `$6000..$65AB`; Submap |
| Mega-CD BIOS / Stack / CDC intern | separat, kein Peak gemessen | separat, kein Peak gemessen | Bibliotheks-Mode-1-Runtime |
| 32X Framebuffer | 72.192 B je Bank | 72.192 B je Bank | 131.072 B je Bank |
| Cartridge-ROM CARTRAM/CDRAM | 1.048.576 B | 1.048.576 B | tatsächliche Dateigröße inkl. Padding |
| Cartridge-RAM konfigurierbares Maximum | 7.340.032 B | 7.340.032 B | 8 MiB Apertur minus 1 MiB ROM |
| Cartridge-RAM tatsächlich initialisiert | nur Laufzeitwert | nur Laufzeitwert | `boot_report.capacity.initialized_bytes` |
| Permanenter Cartridge-Span | 512 B | 512 B | tatsächlich verwendete RGB332-Palette |
| Maximales Gebiet, Geometrie/Texturen | 33.280 B | 369.792 B | vollständige TSC3-Ressource |
| Größter synthetischer Transfer-Span | 4.194.304 B | 4.194.304 B | zuzüglich permanenter Palette; temporär |
| Sprite-Banken auf CD | keine | 306.176 / 82.944 B | AREA00 / AREA06, zusätzlich zum aktiven Gebiet |
| SDRAM Textur-/Metadatenprefix | maximal 65.536 B | maximal 65.536 B | bereits im SH2-BSS enthalten |
| SDRAM Geometriecache | 32.768 B | 32.768 B | 8×2048 B je CPU, bereits im SH2-BSS |
| SDRAM Zeichenlisten | 512 Einträge je CPU | 512 Einträge je CPU | bereits im SH2-BSS |
| PCM RAM / Audio | keine Engine-Allokation | keine Engine-Allokation | kein Audio dieser Phase |

Texturprefixe und Caches sind keine zusätzlichen Pools oberhalb der BSS-Summe.
Framebufferslack wird nicht für Geometrie oder Caches verwendet. Die Arena
verwendet freigegebene Extents der tatsächlich initialisierten Banken und kann
über physisch getrennte Banken laufen. Bank 4 hat keine besondere Behandlung.
Die optionalen Restore-Proben belegen vorübergehend einen freien Span vor dem
Assetladen; sie sind kein dauerhaft belegter RAM-Bestand.

Die unabhängige BASE bleibt kleiner: 57.344 B ROM, 155.088 B SDRAM vor Stacks,
187.856 B einschließlich 32.768 B Stacks (71,7 %). Kein aktiver Cartridge-RAM-
oder Mega-CD-Dienst. Ihr Main-Service bleibt im eigenen normal-int-Image.

Vektoren `$06000000/$06000120`, Einsprünge `$06000240/$06000244`, Headerkopie
32 KiB, Marker, BSS-Nullung und private Stacks werden gemeinsam gebaut.
Master nullt BSS; Slave greift erst nach dem ersten nativen Bootbefehl auf BSS
zu, nachdem Main beide Worker als bereit beobachtet hat. Gemeinsame Szenendaten
liegen hinter dem uncached Alias `$26000000`. Alle acht COMM-Wörter gehören
allein dem Bibliotheksprotokoll. Die BASE verwendet ihren separaten Transport.

Main-Code, Konstanten, Callees, Subimage, Staging und Stack bleiben in Work RAM.
Exception-/IRQ-Fallbacks der Diagnoseroms zeigen ebenfalls auf Work RAM; IRQs
bleiben maskiert. Diese Diagnose ist noch kein Audio-/Gameplay-IRQ-Scheduler.
Main- und SH2-Linkerasserts brechen den Build beim Überlauf ab.
