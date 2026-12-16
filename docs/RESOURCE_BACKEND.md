# Ressourcen-Backends: aktueller Stand Phase 1B.3

Cartridge-RAM und Mega-CD sind über `src/phase1b3` aktiv angeschlossen:
[Integration](CARTRAM_INTEGRATION.md), [Bericht](../reports/PHASE_1B3_REPORT.md).
Main lädt mit der öffentlichen Library in Spans und publiziert nach CRC/Cleanup
begrenzte SH2-Views. `RES_CART_RAM`/`RES_MEGACD` erlauben `res_read/res_map`
nur mit `RES_VIEW_ACTIVE`; ein Resource-Zeiger darf die zugehörige View bzw.
den Workerauftrag nicht überleben. CD-Daten gelangen über Word RAM und Main-
Staging in Cartridge-RAM. SDRAM-Cachekopien haben eigene Lebenszeit. Native
Cart-/CD-Images verwenden ausschließlich den Bibliothekstransport; die alte
`ResTransport`-Deklaration der BASE ist kein zweiter laufender Dienst.

Die folgenden Angaben dokumentieren den historischen Phase-1A-Prototyp; dessen
Unavailable-Zustand gilt nicht mehr für die Phase-1B.3-View-Backends.

# Ressourcen-Backends Phase 1A

`Resource` beschreibt Speicherart, lokale Basis, Bytekapazität, Bankgröße, Alignment und eine relative Latenzklasse. Ein Transportoffset ist kein SH2-Zeiger. Renderer und Sprites benutzen ausschließlich `res_read` beziehungsweise ein geprüftes Mapping. Geometrie liegt im Modul; Texturen können ohne Kopie dort bleiben oder ausdrücklich in den 32-KiB-SDRAM-Cache geladen werden.

| Backend | Implementierung | SH2-Sicht |
|---|---|---|
| Cartridge-ROM | Lesen und direktes Mapping | `0x02000000` gecacht, `0x22000000` cache-through; maximal 4 MiB |
| SH2-SDRAM | Lesen, Mapping, begrenzter Cache | `0x06000000` / `0x26000000`; insgesamt 256 KiB für beide CPUs |
| Mega-CD | `ResRequest` / `ResTransport` als asynchroner Vertrag vorbereitet | Kein direkter Zeiger auf CD Program RAM / Word RAM; gegenwärtig `RES_UNAVAILABLE` |
| Cartridge-RAM | Gleiche Transportgrenze vorbereitet | Gegenwärtig `RES_UNAVAILABLE`; keine Mapper-, Bank- oder Schreibzugriffe |

`res_map` prüft Speicherart, Länge ohne Additionsüberlauf, Alignment und das Überschreiten einer angegebenen Bank. `res_read` kopiert byteweise und kann bei den beiden implementierten linearen Backends Bankgrenzen überqueren. Ein künftiger echter Bankmapper muss das durch begrenzte Teiltransfers ersetzen. `alignment` ist eine Zweierpotenz, mindestens 1. Geometrie wird in eine ausgerichtete lokale Struktur gelesen; es gibt keine unaligned SH2-Wortzugriffe auf Dateidaten.

Die Latenzklasse ist eine Eigenschaft zur späteren Planung, kein gemessener Zeitwert und kein automatischer Scheduler. ROM-Kohärenz setzt unveränderliche Daten voraus. RV bleibt aus; der 68000 führt den laufenden Dienst aus Work RAM aus. 32X-Register, Framebuffer und gemeinsam veränderliche SH2-Daten verwenden cache-through. Beide CPUs benutzen für die gemeinsamen Listen, Cachetexel und Mailbox dieselbe `0x26000000`-Sicht. Dadurch sind keine veralteten gecachten Lesekopien dieses Datenbestands zulässig. Der SH2-Cache ist write-through, die Lesecaches beider CPUs sind nicht automatisch kohärent. [32X-Handbuch, Speicherkarte und Cachezugriffe](https://consolemods.org/wiki/images/e/e9/32X_Hardware_Manual_1994_Sega_text.pdf#page=17).

`res_cache_load` reserviert auf 16 Byte ausgerichtete Bereiche, veröffentlicht den neuen Handle erst nach erfolgreicher Kopie und weist Überbelegung ab. Das ist zunächst ein linearer Szenencache ohne LRU oder implizite Eviction. `res_cache_reset` erhöht die Generation; alle alten Handles müssen vorher freigegeben sein. Die Generation ist derzeit ein Lebenszykluszähler, keine automatische Stale-Handle-Erkennung. Im Prototyp werden keine Handles über einen Szenenwechsel behalten. Wechsel erfolgen ausschließlich ohne ausstehenden Slave-Auftrag. 200 Reloads einschließlich Freigabe und Quellenwechsel laufen beim Boot; der Hosttest führt zusätzlich 2.000 Cachezyklen aus.

Für Mega-CD vorgesehen: Sub-68000 liest und entpackt begrenzte Chunks, Word-RAM-Eigentum wird sequenziert an Main übergeben, Main/DREQ/DMA veröffentlicht vollständig übertragene Daten in einem begrenzten SH2-Ziel. `submit` meldet einen Auftrag an, `poll` darf erst nach vollständiger Übertragung Erfolg liefern. Sequenz, Zielkapazität, Bank-/Sektorgrenzen und Eigentümerwechsel sind vom späteren Transport zu prüfen. Fehler müssen den alten Handle gültig lassen. Der Transport ist **noch nicht implementiert**; kein CD-Boot, kein CDC-Treiber, kein Backup-RAM-Zugriff.

Für Erweiterungs-RAM gelten dieselben Veröffentlichungs- und Lebenszeitregeln. Erst nach separater Hardwarequalifikation dürfen Adressen, Bankumschaltung oder Direktmapping hinzukommen. Der aktuelle Renderer braucht die Erweiterung für keinen Codepfad. Seine Korrektheit hängt ausschließlich von Modul-ROM, SH2-SDRAM und den beiden Framebufferbanken ab.
