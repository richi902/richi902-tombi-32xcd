# Cartridge-RAM: Integration Phase 1B.3

md-cartram **v0.2.0-alpha**, tatsächlicher Release-Commit
`f758eb287d0a7156dfca3b956ac02b618419d95f`, fixiert in
`config/md-cartram.lock.json`. `tools/prepare_cartram.py` prüft Commit und
getrackte Änderungen. Historische CT1B-/CT5-Commits sind keine Abhängigkeiten.
Upstream-Anleitung:
[INTEGRATION.md](https://github.com/richi902/md-cartram/blob/v0.2.0-alpha/docs/INTEGRATION.md).
MIT-/ISC-Hinweise bleiben beim unveränderten Checkout und unter
`src/phase1b3/NOTICE.md` erhalten. Security und Originalressourcen bleiben lokal.

`make phase1b3` baut drei echte Varianten. BASE linkt weder Main-Bibliothek noch
CD-Dienst und bleibt ein unabhängiger normal-int-Rückfall. CARTRAM/CDRAM bauen
auf `examples/native` des fixierten Releases: unveränderter normalisierter
R3-Start, separate CPU-Images, M_OK/S_OK, Image-CRCs und private SDRAM-Restore-
Proben. SH2-Image, BSS und Stacks sind für Tombi vergrößert. Die früheren
`src/cartram/handshake.*` und ihr Modell wurden entfernt. Der Upstream-
Bootverifier benutzt die nativen Ports zuerst; nach dessen Abschluss übernimmt
`mc_comm` exklusiv die acht COMM-Wörter. Kein paralleler Legacy-Transport wird
in diese Images gelinkt. Der Slave schreibt BSS erst nach Masters Bereitschaft.

`tombi_ram_start` ruft `mc_boot_init_v1` mit tatsächlichen ROM-Bytes inklusive
Padding und Ausschlussmaske 0 auf. Alle 16 Banken werden berücksichtigt;
keine Bank-4-Sperre, kein Acht-Banken-Limit, keine vorausgesetzten historischen
Extents. Allokationen verwenden allein die nach Kurzprüfung initialisierte
Kapazität. Optional prüft A die freien Referenzbereiche restaurierend mit
`mc_span_test`; es gibt keinen vollständigen Schreibtest bei jedem Start.

Main-Code einschließlich Bibliothek, Konstanten, IRQ-Fallback, Subimage,
Staging und Stack liegt in Work RAM. `mc_v1_resources_bind/initialize`, Park,
Reclaim und `mc_view_open/close` übernehmen Mapper-Leases und beide Purge-ACKs.
Die Worker greifen erst nach GO zu und bestätigen nach `mc_sh2_dma_drain`.
Zeiger bleiben auf einen Auftrag innerhalb einer View beschränkt. Shared State
nutzt den cache-through-SDRAM-Alias und Publikationsbarrieren. Timeouts/Faults
enden in HOLD; kein erzwungenes Reclaim und keine Retry-Epochen dieser Diagnose.

`RES_CART_RAM` und `RES_MEGACD` sind auf SH2 für explizit aktive View-Ressourcen
freigeschaltet. Ohne `RES_VIEW_ACTIVE` bleiben diese Adressräume unavailable.
Main publiziert die Ressource erst nach `mc_resource_load`, gespeicherter CRC
und erfolgreichem Cleanup. Der native Pfad ist Mega-CD → Word RAM → 4096-B-
Main-Staging → Cartridge-Span → SH2-View. `mc_cd_init/bind/plan/pump/shutdown`
stellen den Dienst; der tatsächliche MCR1-Disc-Index wird gelesen und geprüft.
Die MCR1-Datei liegt reproduzierbar als `RES.MCR;1` bei ISO-LBA 32.
Die bestehenden synthetischen Transfermuster von 12 KiB bis 4 MiB bleiben als
zusätzliche CD-Ressourcen enthalten und werden auf beiden SH2 in drei
Zugriffsmodi geprüft. Zu große Fälle werden anhand echter Kapazität als SKIP
markiert; sie begrenzen weder die Arena noch andere Allokationen.

Permanente Palette zuerst allozieren, pro Gebiet Geometrie/Texturen und danach
Sprites darüber. Verbraucher und Views schließen, Sprites/Gebiet in umgekehrter
Reihenfolge freigeben. Die Palette wird tatsächlich verwendet und bei
Gebietswechsel erneut auf unveränderte CRC geprüft. Die Arena wird nicht mit
Legacy-Allokationen gemischt.

Vollständige Gebietsgeometrie bleibt in Cartridge-RAM. Der Renderer verarbeitet
32-B-Records in Paketen bis 64 Dreiecke, ohne Bankwechsel im Rasterizer. Ein
fester Kamerastand und globale Reihenfolge verhindern Unterschiede durch
Bankgrenzen. Texturen und SDRAM-Blockcache sind begrenzte Arbeitsdaten, keine
künstliche Cartridge-Kapazitätsgrenze. Konvertierte Originaldaten und die
private Daten-CD liegen ausschließlich im ignorierten Buildverzeichnis.

Nachweise und verbleibende Grenzen:
[Bericht](../reports/PHASE_1B3_REPORT.md),
[Hardwareablauf](HARDWARE_TEST_PHASE_1B3.md),
[Budgets](PHASE_1B3_MEMORY.md). Die nativen Dienste sind gebaut und angeschlossen;
ein positiver V1-/Mega-CD-Hardwarelauf ist noch nicht nachgewiesen.
