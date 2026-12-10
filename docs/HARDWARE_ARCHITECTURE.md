# Hardwarearchitektur – Phase 0

Stand: 10.12.2026. **Quellenbeobachtung** beschreibt geprüfte Dokumentation; **berechnet** folgt aus angegebenen Größen; **geschätzt** ist ein Entwurf; **unbekannt** benötigt Messung. Es existiert noch kein Sega-Build und kein Hardwarebenchmark.

## Variantenvergleich

| Kriterium | H: 32X-Modul + echtes Mega-CD | C: reine 32XCD-Disc |
|---|---|---|
| Start | Modulstart; Mega-CD System Mode 1 initialisieren | CD-Boot; 32X-CD-Handshake und SH2-Programm laden |
| Dauerhafte Programmdaten | höchstens 4.194.304 B ROM, direkt adressierbare kalte Routinen/Tabellen | Disc; Code muss vor Ausführung in erreichbaren RAM gelangen |
| Gebietsdaten | Disc, Gebietswechsel mit Ladepause | Disc, gleiche Ladepausen erlaubt |
| Arbeitsspeicher | unveränderte physische RAM-Bänke | identische RAM-Bänke; ROM fällt weg |
| Hauptvorteil (geschätzt) | RAM für häufige Daten; weniger Code-Nachladen | eine Disc; weniger Abhängigkeit von Modulmodell |
| Hauptrisiko (unbekannt) | ROM-Buskonflikte und exaktes älteres EverDrive | Code/Asset-Konkurrenz im RAM und Nachladedruck |
| Phase-0-Bewertung | bevorzugter Versuchskandidat | Referenzvariante bleibt erforderlich |

Die Mega-CD-Dokumentation unterscheidet Modul- und CD-Start ausdrücklich (System Mode 1/2). Das beweist keinen funktionierenden Tombi-Boot auf dem konkreten EverDrive. Ein echter Mega-CD wird vorausgesetzt; FPGA-CD-Emulation eines Flashmoduls ist keine angenommene Zusatzfunktion. [Mega-CD Hardware Manual, Construction, S. 5](https://segaretro.org/images/5/51/Mega-CD_Hardware_Manual.pdf#page=12).

## Speicher und Zugriffswege

| Physischer Bereich | Kapazität | Besitzer/Zugriff im Entwurf |
|---|---:|---|
| 32X SDRAM | 256 KiB | beide SH2; gemeinsamer Bus, kein privater 256-KiB-Speicher pro CPU |
| 32X Framebuffer | 2 × 128 KiB | Anzeige-/Zeichenbank; keine allgemeine Textur-RAM-Erweiterung |
| MD Work RAM | 64 KiB | Main-68000, I/O und Transfersteuerung |
| MD VRAM | 64 KiB | VDP; nur über dessen Ports/DMA |
| Mega-CD Program RAM | 512 KiB | Sub-68000; Main-Zugriff auf ausgewählte Bank unter Buskontrolle |
| Mega-CD Word RAM | 256 KiB | 2M: ganze Bank mit Eigentümerwechsel; 1M/1M: zwei 128-KiB-Bänke |
| Mega-CD PCM RAM | 64 KiB | PCM-Wellenformen, kein SH2-Heap |
| Modul-ROM | ≤ 4 MiB | nur H; schreibgeschützt im Zielmodell |
| Z80 RAM / Backup RAM | je 8 KiB physisch | zusätzliche getrennte Sonderbereiche; Backup nicht als Laufzeitheap |

Kapazitäten aus Projektvorgabe; VDP/Z80-Einordnung gegen [Genesis Technical Overview, S. 2](https://segaretro.org/images/1/18/GenesisTechnicalOverview.pdf#page=2) und Word-RAM-Modi gegen [Mega-CD Hardware Manual, Mapping, S. 12–16](https://segaretro.org/images/5/51/Mega-CD_Hardware_Manual.pdf#page=19) geprüft. Diese Tabelle ist **kein addierbarer SH2-Adressraum**.

### Vorgeschlagene Transferkette (geschätzt)

1. Sub-68000 veranlasst Disc-Lesen; CDC transferiert in gewählte CD-RAM-Ziele.
2. Sub verarbeitet/entpackt einen begrenzten Block in Program RAM oder seiner Word-RAM-Bank.
3. Word-RAM-Bank wird mit Längenprüfung und Sequenznummer an Main übergeben.
4. Main schreibt Wörter in die 32X-DREQ-FIFO; SH2-DMA übernimmt in einen fest reservierten SDRAM-Zielpuffer.
5. Erst nach vollständigem DMA und Synchronisation wird die neue Ressource sichtbar. Alte Ressource bleibt bis zum Abschluss referenziert; der Budgetentwurf erlaubt dafür nur begrenzte Chunks, keine zwei vollständigen Level.

Die SH2 haben in diesem Modell **keinen direkten Zugriff auf CD Program RAM, Word RAM oder MD Work RAM**. ROM-Direktzugriff ersetzt nicht die Übertragung dynamischer CD-Daten.

```mermaid
flowchart LR
    CD["Disc"] --> CDC["CDC / Sub-68000"]
    CDC --> PRG["CD Program RAM
512 KiB"]
    PRG --> WRAM["Word RAM
2M oder 1M/1M"]
    WRAM --> MAIN["Main-68000
64 KiB Work RAM"]
    MAIN --> FIFO["32X DREQ FIFO"]
    FIFO --> SDRAM["SH2-DMA → SDRAM
256 KiB gemeinsam"]
    ROM["Modul-ROM ≤4 MiB
nur Hybrid"] --> SDRAM
    SDRAM --> FB["Zeichenbank 128 KiB
zweite Bank: Anzeige"]
    MAIN --> VDP["VDP → VRAM 64 KiB"]
    CDC --> PCM["PCM RAM 64 KiB"]
```

Pfeile zeigen den geplanten Datenfluss mit CPU-/DMA-Vermittlung, keine beliebige direkte Verbindung zwischen Adressräumen. ROM→SDRAM steht für Kopieren bzw. Cache-/Ladezugriffe; ausführbarer ROM-Code bleibt von Bus-Arbitration abhängig.

### Busregeln und Fehlerquellen

Das 32X-Handbuch beschreibt ROM-Arbitration, RV-Sperre, FM-Zugriffsbesitz, DREQ-FIFO und nicht kohärente SH2-Caches. Kontrollwörter daher cache-through, Nutzdaten mit expliziter Veröffentlichung; kein unkontrolliertes gleichzeitiges Schreiben. [32X Hardware Manual, §§3.1, 3.5, 4](https://consolemods.org/wiki/images/e/e9/32X_Hardware_Manual_1994_Sega_text.pdf#page=66).

**Entwurfsfolge:** Hotcode ins SDRAM/Cache; Main-68000 während Renderarbeit aus Work RAM ausführen. ROM-Blöcke bündeln und RV nur in abgestimmten Transferfenstern setzen. Lange SH2-ROM-Warteschleifen dürfen keinen Boot-/Audio-Deadlock erzeugen. Auto-Fill und SH2-Schreiben an dieselbe Zeichenbank müssen getrennt werden. Für FIFO-, VDP- und CDC-DMA gelten unterschiedliche Quellen, Ziele und Zeitfenster; es gibt keine universelle DMA zwischen beliebigen RAM-Pools.

Word-RAM→MD-VDP-DMA benötigt den richtigen Eigentümer und die dokumentierte Quelladresskorrektur. **Word-RAM→VDP-Capture-DMA→SH2 wird nicht eingeplant:** die 32X-Dokumentation warnt bei CD vor undefinierten Daten durch Timing. Als erste überprüfbare Route dient CPU-write FIFO→SH2-DMA. [Mega-CD DMA-Supplement, S. 61](https://segaretro.org/images/5/51/Mega-CD_Hardware_Manual.pdf#page=68), [32X-Bugs/Quirks mit Handbuchhinweis](https://github-wiki-see.page/m/viciious/32XDK/wiki/Bugs-and-quirks).

## Entscheidung und Nachweise

**Empfehlung (geschätzt):** H als erste Versuchsarchitektur; C als Gegenprobe mit identischen Daten und Grafikvorgaben. Ein Gewinner ist noch nicht gemessen. 4 MiB bedeuten Dateigröße inklusive Header, Padding und aller Tabellen; keine Erweiterungs-RAM- oder Mapper-Annahme.

Vor Festlegung: konkretes EverDrive-Modell/Firmware erfassen; Boot, BIOS-Region und Disc-Initialisierung testen; FIFO-Durchsatz unter parallelem Rendering messen; ROM/SDRAM-Konflikte und beide Word-RAM-Modi vergleichen. Die Detailbudgets stehen in [MEMORY_BUDGET.md](MEMORY_BUDGET.md), die Aufgabenverteilung in [CPU_DISTRIBUTION.md](CPU_DISTRIBUTION.md).
