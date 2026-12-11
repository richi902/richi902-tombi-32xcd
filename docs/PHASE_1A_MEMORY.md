# Tatsächliches Speicherbudget Phase 1A

Stand: 11.12.2026. **Aus echten SH2-/m68k-ELFs und Linkermaps berechnet**, keine simulierte Geometriegesamtladung. [Buildmetadaten](../reports/phase1a/builds.json), [CSV](../reports/phase1a/memory_budget.csv), [JSON](../reports/phase1a/memory_budget.json), [SH2-Linkermap](../reports/phase1a/synthetic-sh2.map), [68000-Linkermap](../reports/phase1a/synthetic-md.map). Original- und synthetischer Build besitzen denselben SDRAM-Bedarf, weil Geometrie und Texturen im ROM liegen und der Cache feste Kapazität hat.

| SH2-SDRAM-Belegung | Byte |
|---|---:|
| Vektoren, Startup, nativer Code, initialisierte Daten | 20.000 |
| 2.048 DrawTriangles à 48 Byte | 98.304 |
| expliziter Texturcache | 32.768 |
| 1.440 Benchmarkresultate à 44 Byte | 63.360 |
| übriges BSS, Deskriptoren, Guards und Alignment | 1.792 |
| **Code/Daten/BSS tatsächlich gelinkt** | **216.224** |
| Masterstack einschließlich 64-Byte-Wächter | 16.384 |
| Slavestack einschließlich 64-Byte-Wächter | 16.384 |
| **Gesamte feste Reservierung** | **248.992** |
| nicht vergeben | 13.152 |
| **physisch gemeinsam verfügbar** | **262.144** |

Masterstack: `0x06038000..0x0603BFFF`; Slavestack: `0x0603C000..0x0603FFFF`; jeweils unterste 64 Byte Wächter. Beide CPUs teilen das SDRAM. Keine implizite Verdoppelung der Kapazität durch zwei CPUs, kein Heap. Der Linker begrenzt das Datenende zusätzlich auf `0x06038000`. Lokale Transform-/Cliparrays und 256-Byte-Lichttabellen verwenden diese Stacks; ihr dynamischer Hochwasserstand ist noch unbekannt. Guards werden im Prototyp geprüft, besitzen aber keinen Schutz gegen beliebig weite Überschreibung.

| Getrennter Speicher | Belegung / Grenze |
|---|---|
| Framebuffer A | 72.192 / 131.072 Byte |
| Framebuffer B | 72.192 / 131.072 Byte |
| 68000 Work RAM: Dienst + BSS | 330 Byte, dazu konservativ 4.096 Byte Stackreserve |
| Mega-Drive-VDP VRAM | 38 Fonttiles = 1.216 Byte; separate Plane-/Scroll-/SAT-Adressen aus Startup |
| synthetische ROM einschließlich Padding | 57.344 / 4.194.304 Byte |
| private Original-ROM einschließlich Padding | 131.072 / 4.194.304 Byte |
| Mega-CD RAM / Erweiterungs-RAM | kein Runtimebudget, nicht benötigt |

Framebufferkosten sind 512 Byte Linientabelle + 320×224 Byte Pixel. Kleinere Profile verringern den Rasteraufwand, reservieren aber dieselben Banken. ROM-/CD-/VDP-/Framebuffer-RAM sind keine zusätzlichen SH2-Heapbereiche.

Die größte ausgewählte Original-Texturmenge umfasst 5.248 Byte einschließlich synthetischem Marker; alle fünf Szenen passen einzeln in den 32-KiB-Cache. Der Cachehochstand wird zur Laufzeit angezeigt. Ein Szenenwechsel setzt die Belegung nach Abschluss aller Leser zurück. Die Originalgeometrie wird direkt aus ROM gelesen, niemals als vollständiges Gebiet ins SDRAM kopiert. Dieses Budget darf deshalb nicht als Nachweis interpretiert werden, dass AREA06 mit allen 6.910 Originalpolygonen gleichzeitig in den Arbeitsspeicher passt.
