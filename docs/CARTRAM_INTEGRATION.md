# Cartridge-RAM: Integrationsstand Phase 1B

Fixierter öffentlicher Stand: `3e3560d501ce0df8450230ab75201c52b1a39baf`,
Repository https://github.com/richi902/md-cartram, Lockdatei
`config/md-cartram.lock.json`. MIT und Drittanbieterhinweise im unveränderten
Checkout unter `reference/md-cartram/{LICENSE,NOTICE.md,LICENSES}`.
`python3 tools/prepare_cartram.py` prüft Commit und Änderungen an getrackten Dateien.
Der Build erstellt Main68k-/SH2-Archive und das Mega-CD-Submodul. BASE linkt sie
absichtlich nicht: Standardrenderer bleibt ohne Cartridge-RAM lauffähig.

`src/cartram/integration.c` nutzt `mc_boot_init`, `mc_span_read` und die öffentliche
CRC-Funktion. Es enthält keine Mapperregisterzugriffe. Der Startadapter erwartet
qualifizierte Extents vom Aufrufer, tatsächliche gepaddete ROM-Bytes und ein
nullinitialisiertes Gerät. Er begrenzt Kandidaten plus reservierte Banken auf acht,
also höchstens 16 Stichproben. Das 2–3-s-Ziel ist nicht hardwaregemessen.
Unzulässige Argumente werden vor Geräteänderung abgewiesen; solche Fehler dürfen
niemals als erfolgreiche Neuinitialisierung eines zuvor aktiven Geräts gelten.
Es gibt keinen vorkonfigurierten freigegebenen Bereich und keinen automatischen
Volltest. Historische CT5-12-KiB-Nachweise sind keine Freigabe ganzer Banken.

## Noch erforderlicher Zielpfad

Der bestehende Main68k-Dienst arbeitet mit `-mshort`, die Bibliothek mit normalem
32-Bit-int-ABI. Direkte gemischte Aufrufe wären falsch. Nötig ist ein eigener
normal-int-Main68k-Dienst mit festbreiten Mailboxfeldern sowie RAM-residentem Code,
Konstanten, Stack und Staging. Beide SH2 müssen einen Parkauftrag bestätigen,
bevor `mc_v1_initialize/reclaim`, Bootscan, Mapper oder CD-Dienst ausgeführt werden.
Danach Arena und `mc_view_open` mit Grant/Reclaim und beiden Purge-ACKs verwenden.
Ein Timeout muss HOLD auslösen. Keine erzwungene Rücknahme des Busses.
Ein SH2-Direktzeiger gilt nur während des banklokalen Leases; `Resource.base`
darf deshalb nicht einfach auf einen dauerhaft gültig angenommenen Mapperzeiger
zeigen. Aktuell bleiben `RES_CART_RAM` und `RES_MEGACD` im Renderer unavailable.

Für CD: Submodul-CRC prüfen, `mc_cd_init/bind`, `mc_index_open/find`,
`mc_resource_load` mit `tombi_ram_crc`, regelmäßig `mc_cd_pump`, anschließend
`mc_cd_shutdown`. Staging liegt im Main Work RAM. `mc_load_report.cleanup` muss
vor Wiederverwendung ausgewertet werden. Permanente Ressourcen zuerst alloziieren,
Gebietsressourcen darüber und in umgekehrter Reihenfolge freigeben. Dieses
Lebenszyklusmodell ist noch nicht im Renderer implementiert.

Explizite Diagnose fehlt noch: Bytes sichern, Testmuster schreiben, Rücklesen,
Alias-/Bank-/Cachetests und beide SH2, Wiederherstellen und CRC der Sicherung.
Vorher keine Kapazitätserweiterung. 7 MiB bleibt Modellobergrenze.

## Phase 1B.2 (Teilstand)

`make phase1b2` baut jetzt eine separate normal-int-BASE. Controllerassembly
verwendet ein explizites uint32_t-Argument (SP+4); Legacy bleibt getrennt.
Die Bibliothek ist noch nicht an diesen Dienst angeschlossen. Der neue
`src/cartram/handshake`-Controller ist hostgetestete Protokolllogik und benötigt
noch den nativen Transport und beide Worker. Keine Hardwareaktivierung daraus
ableiten. Der Bootadapter verbietet Bank 4 auch bei expliziten Kandidaten/Extents.
Historisches CT5-Objekt öffentlich nicht abrufbar, genaue Extents fehlen.
Details und verbleibende Implementierung: `reports/PHASE_1B2_REPORT.md`.
